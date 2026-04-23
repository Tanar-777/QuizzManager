import json
import pytest
from core.config_manager import ConfigManager


def test_load_returns_default_theme_when_no_file(tmp_path, monkeypatch):
    mgr = ConfigManager()
    monkeypatch.setattr(mgr, "get_config_path", lambda: tmp_path / "config.json")
    config = mgr.load()
    assert config["settings"]["theme"] == "blue_night"


def test_load_restores_saved_theme(tmp_path, monkeypatch):
    mgr = ConfigManager()
    monkeypatch.setattr(mgr, "get_config_path", lambda: tmp_path / "config.json")
    (tmp_path / "config.json").write_text(
        json.dumps({"settings": {"theme": "copper_charcoal"}}),
        encoding="utf-8",
    )
    config = mgr.load()
    assert config["settings"]["theme"] == "copper_charcoal"


def test_save_and_reload_preserves_theme(tmp_path, monkeypatch):
    mgr = ConfigManager()
    monkeypatch.setattr(mgr, "get_config_path", lambda: tmp_path / "config.json")
    mgr.save({"courses": [], "settings": {"theme": "violet_deep"}})
    config = mgr.load()
    assert config["settings"]["theme"] == "violet_deep"
