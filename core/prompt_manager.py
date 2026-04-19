# core/prompt_manager.py
from __future__ import annotations

from pathlib import Path

PROMPT_REGISTRY: dict[str, str] = {
    "Synthèse slides":         "synthesis.md",
    "Générateur de questions": "question_generator.md",
    "Assistant notes":         "notes_chat.md",
}

_DEFAULT_BASE = Path(__file__).parent.parent / "prompts"


class PromptManager:
    def __init__(self, base_dir: Path | None = None) -> None:
        self._base = Path(base_dir) if base_dir else _DEFAULT_BASE
        self._ensure_active_prompts()

    def _ensure_active_prompts(self) -> None:
        import shutil
        for filename in PROMPT_REGISTRY.values():
            active = self._base / filename
            default = self._base / "defaults" / filename
            if not active.exists() and default.exists():
                active.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(default, active)

    def list_prompts(self) -> list[str]:
        return list(PROMPT_REGISTRY.keys())

    def load(self, name: str) -> str:
        filename = PROMPT_REGISTRY[name]  # raises KeyError if unknown
        return (self._base / filename).read_text(encoding="utf-8")

    def save(self, name: str, content: str) -> None:
        filename = PROMPT_REGISTRY[name]
        path = self._base / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def reset_to_default(self, name: str) -> str:
        filename = PROMPT_REGISTRY[name]
        default = (self._base / "defaults" / filename).read_text(encoding="utf-8")
        (self._base / filename).write_text(default, encoding="utf-8")
        return default
