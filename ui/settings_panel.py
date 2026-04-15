from typing import Callable
import customtkinter as ctk

from ui.theme import (
    BG_SIDEBAR, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM,
    ACCENT, ACCENT_HOVER, DIFF_COLORS, DIFF_ICONS,
    FONT_META, FONT_SMALL, FONT_BUTTON, FONT_TINY,
)

_KNOWN_TYPES = ["mcq"]  # extend as new renderers are added
_TYPE_LABELS = {"mcq": "MCQ"}

_DIFF_ORDER = ["easy", "medium", "hard", "mixed"]
_DIFF_LABELS = {"easy": "Facile", "medium": "Moyen", "hard": "Difficile", "mixed": "Mixte"}


class SettingsPanel(ctk.CTkFrame):
    def __init__(self, parent, on_settings_changed: Callable[[dict], None], **kwargs):
        super().__init__(parent, **kwargs)
        self._on_settings_changed = on_settings_changed

        self._diff_vars: dict[str, ctk.BooleanVar] = {}
        self._type_vars: dict[str, ctk.BooleanVar] = {}

        self.configure(fg_color="#151c2b", corner_radius=0)
        self._build()

    # ── Public API ────────────────────────────────────────────────────────────

    def get_settings(self) -> dict:
        return {
            "randomize_order": self._order_btn.get() == "Aléatoire",
            "correction_mode": "direct" if self._correction_btn.get() == "Directe" else "final",
            "difficulties": [d for d, v in self._diff_vars.items() if v.get()],
            "question_types": [t for t, v in self._type_vars.items() if v.get()],
        }

    def load_settings(self, settings: dict) -> None:
        self._order_btn.set("Aléatoire" if settings.get("randomize_order", True) else "Original")
        mode = "Directe" if settings.get("correction_mode") == "direct" else "À la fin"
        self._correction_btn.set(mode)
        diffs = settings.get("difficulties", _DIFF_ORDER)
        for d, var in self._diff_vars.items():
            var.set(d in diffs)
        types = settings.get("question_types", _KNOWN_TYPES)
        for t, var in self._type_vars.items():
            var.set(t in types)

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self):
        # Separator line
        ctk.CTkFrame(self, height=1, fg_color="#2a3347").pack(fill="x")

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="x", padx=10, pady=8)

        # Section: Ordre
        self._section_label(inner, "Ordre")
        self._order_btn = ctk.CTkSegmentedButton(
            inner, values=["Aléatoire", "Original"],
            command=self._changed, font=FONT_SMALL,
        )
        self._order_btn.set("Aléatoire")
        self._order_btn.pack(fill="x", pady=(2, 6))

        # Section: Correction
        self._section_label(inner, "Correction")
        self._correction_btn = ctk.CTkSegmentedButton(
            inner, values=["À la fin", "Directe"],
            command=self._changed, font=FONT_SMALL,
        )
        self._correction_btn.set("À la fin")
        self._correction_btn.pack(fill="x", pady=(2, 6))

        # Section: Difficulté
        self._section_label(inner, "Difficulté")
        diff_grid = ctk.CTkFrame(inner, fg_color="transparent")
        diff_grid.pack(fill="x", pady=(2, 6))
        diff_grid.columnconfigure((0, 1), weight=1)
        for i, d in enumerate(_DIFF_ORDER):
            var = ctk.BooleanVar(value=True)
            self._diff_vars[d] = var
            color = DIFF_COLORS.get(d, TEXT_SECONDARY)
            icon = DIFF_ICONS.get(d, "")
            cb = ctk.CTkCheckBox(
                diff_grid,
                text=f"{icon} {_DIFF_LABELS[d]}",
                variable=var,
                command=self._changed,
                font=FONT_SMALL,
                text_color=color,
                fg_color=color,
                hover_color=color,
                checkmark_color="#111827",
                border_color="#3a4460",
            )
            cb.grid(row=i // 2, column=i % 2, sticky="w", padx=2, pady=1)

        # Section: Types
        self._section_label(inner, "Types")
        for t in _KNOWN_TYPES:
            var = ctk.BooleanVar(value=True)
            self._type_vars[t] = var
            ctk.CTkCheckBox(
                inner,
                text=_TYPE_LABELS.get(t, t),
                variable=var,
                command=self._changed,
                font=FONT_SMALL,
                text_color=TEXT_SECONDARY,
                border_color="#3a4460",
            ).pack(anchor="w", pady=1)

    def _section_label(self, parent, text: str):
        ctk.CTkLabel(
            parent, text=text.upper(),
            text_color=TEXT_DIM, font=FONT_TINY,
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

    def _changed(self, *_):
        self._on_settings_changed(self.get_settings())
