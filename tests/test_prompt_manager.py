# tests/test_prompt_manager.py
from pathlib import Path
import pytest
from core.prompt_manager import PromptManager, PROMPT_REGISTRY


def _make_pm(tmp_path: Path) -> PromptManager:
    defaults = tmp_path / "defaults"
    defaults.mkdir()
    for filename in PROMPT_REGISTRY.values():
        (tmp_path / filename).write_text(f"active:{filename}", encoding="utf-8")
        (defaults / filename).write_text(f"default:{filename}", encoding="utf-8")
    return PromptManager(base_dir=tmp_path)


def test_registry_contains_required_keys():
    assert "Synthèse slides" in PROMPT_REGISTRY
    assert "Générateur de questions" in PROMPT_REGISTRY
    assert "Assistant notes" in PROMPT_REGISTRY


def test_list_prompts_returns_all_keys(tmp_path):
    pm = _make_pm(tmp_path)
    names = pm.list_prompts()
    assert set(names) == set(PROMPT_REGISTRY.keys())


def test_load_reads_active_file(tmp_path):
    pm = _make_pm(tmp_path)
    content = pm.load("Synthèse slides")
    assert content == "active:synthesis.md"


def test_load_unknown_name_raises(tmp_path):
    pm = _make_pm(tmp_path)
    with pytest.raises(KeyError):
        pm.load("Inexistant")


def test_save_writes_to_active_file(tmp_path):
    pm = _make_pm(tmp_path)
    pm.save("Synthèse slides", "new content")
    assert (tmp_path / "synthesis.md").read_text(encoding="utf-8") == "new content"


def test_reset_copies_default_and_returns_content(tmp_path):
    pm = _make_pm(tmp_path)
    result = pm.reset_to_default("Synthèse slides")
    assert result == "default:synthesis.md"
    assert (tmp_path / "synthesis.md").read_text(encoding="utf-8") == "default:synthesis.md"


def test_load_assistant_notes(tmp_path):
    pm = _make_pm(tmp_path)
    content = pm.load("Assistant notes")
    assert content == "active:notes_chat.md"
