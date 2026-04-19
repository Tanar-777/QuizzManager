import json
from pathlib import Path
from unittest.mock import patch
import pytest
from core.llm_config import LLMConfig, LLMConfigManager


class _FakeCfg:
    """Minimal stand-in for ConfigManager that redirects to a temp file."""
    def __init__(self, path: Path):
        self._path = path
    def get_config_path(self) -> Path:
        return self._path


def test_load_returns_defaults_when_no_file(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    cfg = mgr.load()
    assert cfg.provider == "anthropic"
    assert cfg.model == "claude-sonnet-4-6"
    assert cfg.base_url == ""
    assert cfg.temperature == 0.7
    assert cfg.max_tokens == 1024


def test_load_reads_existing_llm_section(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({
        "llm": {
            "provider": "openai",
            "model": "gpt-4o",
            "base_url": "https://api.openai.com/v1",
            "defaults": {"temperature": 0.3, "max_tokens": 512},
            "profiles": {},
        }
    }))
    mgr = LLMConfigManager(_FakeCfg(p))
    cfg = mgr.load()
    assert cfg.provider == "openai"
    assert cfg.model == "gpt-4o"
    assert cfg.base_url == "https://api.openai.com/v1"
    assert cfg.temperature == 0.3
    assert cfg.max_tokens == 512


def test_save_writes_llm_section(tmp_path):
    p = tmp_path / "config.json"
    mgr = LLMConfigManager(_FakeCfg(p))
    mgr.save(LLMConfig(
        provider="anthropic", model="claude-haiku-4-5-20251001",
        base_url="", temperature=0.5, max_tokens=512,
    ))
    data = json.loads(p.read_text())
    assert data["llm"]["provider"] == "anthropic"
    assert data["llm"]["defaults"]["temperature"] == 0.5
    assert data["llm"]["defaults"]["max_tokens"] == 512


def test_save_preserves_other_top_level_keys(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({"courses": ["some/path"], "settings": {"randomize_order": False}}))
    mgr = LLMConfigManager(_FakeCfg(p))
    mgr.save(LLMConfig(provider="anthropic", model="claude-sonnet-4-6",
                       base_url="", temperature=0.7, max_tokens=1024))
    data = json.loads(p.read_text())
    assert data["courses"] == ["some/path"]
    assert data["settings"]["randomize_order"] is False


def test_save_preserves_existing_profiles(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({
        "llm": {"profiles": {"question_gen": {"temperature": 0.2}}}
    }))
    mgr = LLMConfigManager(_FakeCfg(p))
    mgr.save(LLMConfig(provider="anthropic", model="claude-sonnet-4-6",
                       base_url="", temperature=0.7, max_tokens=1024))
    data = json.loads(p.read_text())
    assert data["llm"]["profiles"]["question_gen"]["temperature"] == 0.2


def test_has_api_key_false_when_keyring_returns_none(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.get_password", return_value=None):
        assert mgr.has_api_key("anthropic") is False


def test_has_api_key_true_when_keyring_has_value(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.get_password", return_value="sk-ant-xxx"):
        assert mgr.has_api_key("anthropic") is True


def test_get_api_key_calls_correct_service(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.get_password", return_value="sk-ant-xxx") as mock_get:
        result = mgr.get_api_key("anthropic")
        mock_get.assert_called_once_with("QuizManager/anthropic", "api_key")
        assert result == "sk-ant-xxx"


def test_set_api_key_calls_correct_service(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.set_password") as mock_set:
        mgr.set_api_key("openai", "sk-openai-xxx")
        mock_set.assert_called_once_with("QuizManager/openai", "api_key", "sk-openai-xxx")


def test_keyring_unavailable_get_returns_none(tmp_path):
    import keyring.errors
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.get_password", side_effect=Exception("No backend")):
        assert mgr.get_api_key("anthropic") is None


def test_keyring_unavailable_set_does_not_raise(tmp_path):
    mgr = LLMConfigManager(_FakeCfg(tmp_path / "config.json"))
    with patch("keyring.set_password", side_effect=Exception("No backend")):
        mgr.set_api_key("anthropic", "sk-xxx")  # must not raise
