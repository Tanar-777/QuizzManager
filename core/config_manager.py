import json
import sys
from pathlib import Path
from typing import Any


_DEFAULT_SETTINGS: dict[str, Any] = {
    "randomize_order": True,
    "correction_mode": "final",       # "final" | "direct"
    "difficulties": ["easy", "medium", "hard", "mixed"],
    "question_types": ["mcq"],
    "theme": "blue_night",
}

_DEFAULT_CONFIG: dict[str, Any] = {
    "courses": [],
    "settings": _DEFAULT_SETTINGS,
}


class ConfigManager:
    def get_config_path(self) -> Path:
        if sys.platform == "win32":
            base = Path.home() / "AppData" / "Local" / "QuizManager"
        else:
            base = Path.home() / ".config" / "quizmanager"
        return base / "app_config.json"

    def load(self) -> dict[str, Any]:
        path = self.get_config_path()
        if not path.exists():
            return dict(_DEFAULT_CONFIG)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            # Ensure all expected keys exist (forward-compatible)
            config = dict(_DEFAULT_CONFIG)
            config["courses"] = data.get("courses", [])
            saved_settings = data.get("settings", {})
            config["settings"] = {**_DEFAULT_SETTINGS, **saved_settings}
            return config
        except (json.JSONDecodeError, OSError):
            return dict(_DEFAULT_CONFIG)

    def save(self, config: dict[str, Any]) -> None:
        path = self.get_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        # Atomic write via temp file
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
