import tkinter as tk
from typing import Callable, Optional

import customtkinter as ctk

from core.models import ShuffledQuestion
from ui.renderers.base import QuestionRenderer
from ui.theme import (
    BG_CARD, BG_EXPLAIN,
    BG_OPTION,
    TEXT_PRIMARY, TEXT_SECONDARY,
    TEXT_EXPLAIN,
    ACCENT, ACCENT_HOVER,
    DIFF_COLORS,
    CORRECT_BG, CORRECT_TEXT,
    FONT_BODY, FONT_OPTION, FONT_SMALL, FONT_META,
)


class OpenRenderer(QuestionRenderer):
    """Renderer for open-answer questions."""

    def __init__(self):
        self._textbox: Optional[ctk.CTkTextbox] = None
        self._explanation_frame: Optional[ctk.CTkFrame] = None
        self._expected_answer: str = ""
        self._on_answered: Optional[Callable] = None
        self._validate_btn: Optional[ctk.CTkButton] = None

    def render(
        self,
        parent,
        sq: ShuffledQuestion,
        on_answered: Optional[Callable[[None], None]] = None,
    ) -> ctk.CTkFrame:
        q = sq.question
        self._expected_answer = q.options[0] if q.options else ""
        self._on_answered = on_answered
        self._validated = False

        diff_color = DIFF_COLORS.get(q.difficulty, TEXT_SECONDARY)

        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=8,
                            border_width=2, border_color=diff_color)

        # Header (plain tk)
        header = tk.Frame(card, bg=BG_CARD)
        header.pack(fill="x", padx=14, pady=(12, 0))
        tk.Label(header, text=q.topic, fg=TEXT_SECONDARY, bg=BG_CARD,
                 font=FONT_SMALL, anchor="w").pack(side="left")
        tk.Label(header, text="Question ouverte", fg=diff_color, bg=BG_CARD,
                 font=(*FONT_SMALL[:2], "bold"), anchor="e").pack(side="right")

        # Question text (plain tk)
        tk.Label(
            card, text=q.question,
            fg=TEXT_PRIMARY, bg=BG_CARD, font=FONT_BODY,
            wraplength=580, justify="left", anchor="w",
        ).pack(anchor="w", padx=14, pady=(8, 8))

        # Text input
        self._textbox = ctk.CTkTextbox(
            card, height=90,
            fg_color=BG_OPTION, text_color=TEXT_PRIMARY,
            font=FONT_OPTION, border_width=1, border_color="#2a3a55",
            corner_radius=5,
        )
        self._textbox.pack(fill="x", padx=14, pady=(0, 8))

        # Valider button (direct mode only)
        if on_answered is not None:
            self._validate_btn = ctk.CTkButton(
                card, text="Valider →", font=FONT_META,
                fg_color=ACCENT, hover_color=ACCENT_HOVER,
                height=28, width=100,
                command=self._handle_validate,
            )
            self._validate_btn.pack(anchor="e", padx=14, pady=(0, 8))
        else:
            self._validate_btn = None

        # Explanation block (hidden until correction)
        self._explanation_frame = ctk.CTkFrame(card, fg_color="transparent")

        expected_frame = ctk.CTkFrame(self._explanation_frame, fg_color=CORRECT_BG, corner_radius=5)
        expected_frame.pack(fill="x", padx=0, pady=(0, 4))
        tk.Label(expected_frame, text="Réponse attendue :",
                 fg=CORRECT_TEXT, bg=CORRECT_BG,
                 font=(*FONT_SMALL[:2], "bold"), anchor="w").pack(anchor="w", padx=10, pady=(6, 2))
        tk.Label(expected_frame, text=self._expected_answer or "(non renseignée)",
                 fg=CORRECT_TEXT, bg=CORRECT_BG, font=FONT_SMALL,
                 wraplength=560, justify="left", anchor="w").pack(anchor="w", padx=10, pady=(0, 6))

        explain_frame = ctk.CTkFrame(self._explanation_frame, fg_color=BG_EXPLAIN, corner_radius=5)
        explain_frame.pack(fill="x")
        tk.Label(explain_frame, text=f"💡 {q.explanation}",
                 fg=TEXT_EXPLAIN, bg=BG_EXPLAIN, font=FONT_SMALL,
                 wraplength=560, justify="left", anchor="w").pack(padx=10, pady=8, anchor="w")

        ctk.CTkFrame(card, fg_color="transparent", height=6).pack()

        return card

    # ── Interface ─────────────────────────────────────────────────────────────

    def get_answer(self) -> Optional[int]:
        return None

    def get_text_answer(self) -> str:
        if self._textbox is None:
            return ""
        return self._textbox.get("1.0", "end-1c").strip()

    def show_correction(self, correct_index: int = -1) -> None:
        if self._textbox:
            self._textbox.configure(state="disabled")
        if self._validate_btn:
            self._validate_btn.configure(state="disabled")
        if self._explanation_frame:
            self._explanation_frame.pack(fill="x", padx=14, pady=(0, 8))

    # ── Direct mode ───────────────────────────────────────────────────────────

    def _handle_validate(self) -> None:
        if self._validated:
            return
        self._validated = True
        self.show_correction()
        if self._on_answered:
            self._on_answered(None)
