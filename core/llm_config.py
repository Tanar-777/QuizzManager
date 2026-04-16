import json
import keyring
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from core.config_manager import ConfigManager

_KEYRING_USER = "api_key"
_DEFAULTS = {
    "provider": "anthropic",
    "model": "claude-sonnet-4-6",
    "base_url": "",
    "temperature": 0.7,
    "max_tokens": 1024,
}


@dataclass
class LLMConfig:
    provider: str    # "anthropic" | "openai"
    model: str
    base_url: str    # empty for Anthropic
    temperature: float
    max_tokens: int


class LLMConfigManager:
    def __init__(self, config_manager: "ConfigManager") -> None:
        self._path: Path = config_manager.get_config_path()

    # ── File I/O ──────────────────────────────────────────────────────────────

    def _read_raw(self) -> dict:
        if not self._path.exists():
            return {}
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _write_raw(self, data: dict) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self._path)

    # ── Public API ────────────────────────────────────────────────────────────

    def load(self) -> LLMConfig:
        llm = self._read_raw().get("llm", {})
        defaults = llm.get("defaults", {})
        return LLMConfig(
            provider=llm.get("provider", _DEFAULTS["provider"]),
            model=llm.get("model", _DEFAULTS["model"]),
            base_url=llm.get("base_url", _DEFAULTS["base_url"]),
            temperature=defaults.get("temperature", _DEFAULTS["temperature"]),
            max_tokens=defaults.get("max_tokens", _DEFAULTS["max_tokens"]),
        )

    def save(self, config: LLMConfig) -> None:
        raw = self._read_raw()
        existing_profiles = raw.get("llm", {}).get("profiles", {})
        raw["llm"] = {
            "provider": config.provider,
            "model": config.model,
            "base_url": config.base_url,
            "defaults": {
                "temperature": config.temperature,
                "max_tokens": config.max_tokens,
            },
            "profiles": existing_profiles,
        }
        self._write_raw(raw)

    # ── Keyring ───────────────────────────────────────────────────────────────

    def get_api_key(self, provider: str) -> Optional[str]:
        try:
            return keyring.get_password(f"QuizManager/{provider}", _KEYRING_USER)
        except Exception:
            return None

    def set_api_key(self, provider: str, key: str) -> None:
        try:
            keyring.set_password(f"QuizManager/{provider}", _KEYRING_USER, key)
        except Exception:
            pass  # keyring unavailable; caller checks has_api_key after

    def has_api_key(self, provider: str) -> bool:
        return bool(self.get_api_key(provider))
