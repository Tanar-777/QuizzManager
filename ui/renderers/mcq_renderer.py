from typing import Callable, Optional
import customtkinter as ctk

from core.models import ShuffledQuestion
from ui.renderers.base import QuestionRenderer
from ui.theme import (
    BG_CARD, BG_OPTION, BG_EXPLAIN,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_OPTION, TEXT_EXPLAIN,
    ACCENT_RADIO, ACCENT,
    DIFF_COLORS,
    CORRECT_BG, CORRECT_TEXT, WRONG_BG, WRONG_TEXT, TEXT_DIM,
    FONT_BODY, FONT_OPTION, FONT_SMALL, FONT_META,
)


class MCQRenderer(QuestionRenderer):
    def __init__(self):
        self._var: Optional[ctk.IntVar] = None
        self._option_widgets: list[tuple] = []   # (CTkFrame, CTkRadioButton)
        self._options: list[str] = []
        self._explanation_frame: Optional[ctk.CTkFrame] = None
        self._correct_index: int = -1
        self._on_answered: Optional[Callable] = None
        self._answered: bool = False

    def render(
        self,
        parent: ctk.CTkScrollableFrame,
        sq: ShuffledQuestion,
        on_answered: Optional[Callable[[str, int], None]] = None,
    ) -> ctk.CTkFrame:
        """
        Render a MCQ card.

        on_answered(question_id, chosen_index) — optional callback for direct
        correction mode; called the first time the user selects an option.
        """
        q = sq.question
        self._var = ctk.IntVar(value=-1)
        self._option_widgets = []
        self._options = sq.shuffled_options
        self._correct_index = sq.correct_index
        self._on_answered = on_answered
        self._answered = False

        diff_color = DIFF_COLORS.get(q.difficulty, TEXT_SECONDARY)

        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=8,
                            border_width=2, border_color=diff_color)

        # Header: topic left, difficulty badge right
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(12, 0))
        ctk.CTkLabel(header, text=q.topic, text_color=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left")
        ctk.CTkLabel(header, text=q.difficulty, text_color=diff_color, font=(*FONT_SMALL[:2], "bold")).pack(side="right")

        # Question text
        ctk.CTkLabel(
            card, text=q.question,
            text_color=TEXT_PRIMARY, font=FONT_BODY,
            wraplength=580, justify="left",
        ).pack(anchor="w", padx=14, pady=(8, 10))

        # Options
        for i, opt in enumerate(sq.shuffled_options):
            frame = ctk.CTkFrame(card, fg_color=BG_OPTION, corner_radius=5)
            frame.pack(fill="x", padx=14, pady=2)
            rb = ctk.CTkRadioButton(
                frame, text=opt, variable=self._var, value=i,
                text_color=TEXT_OPTION, font=FONT_OPTION,
                fg_color=ACCENT_RADIO, hover_color=ACCENT,
                command=lambda idx=i: self._handle_select(idx),
            )
            rb.pack(anchor="w", padx=8, pady=6)
            self._option_widgets.append((frame, rb))

        # Explanation (hidden until correction)
        self._explanation_frame = ctk.CTkFrame(card, fg_color=BG_EXPLAIN, corner_radius=5)
        ctk.CTkLabel(
            self._explanation_frame,
            text=f"💡 {q.explanation}",
            text_color=TEXT_EXPLAIN, font=FONT_SMALL,
            wraplength=560, justify="left",
        ).pack(padx=10, pady=8, anchor="w")

        # Bottom padding
        ctk.CTkFrame(card, fg_color="transparent", height=6).pack()

        return card

    def get_answer(self) -> Optional[int]:
        val = self._var.get()
        return val if val >= 0 else None

    def show_correction(self, correct_index: int) -> None:
        chosen = self._var.get()
        for i, (frame, rb) in enumerate(self._option_widgets):
            rb.configure(state="disabled")
            if i == correct_index:
                frame.configure(fg_color=CORRECT_BG)
                rb.configure(text=f"✓ {self._options[i]}", text_color=CORRECT_TEXT)
            elif i == chosen and chosen != correct_index:
                frame.configure(fg_color=WRONG_BG)
                rb.configure(text=f"✗ {self._options[i]}", text_color=WRONG_TEXT)
            else:
                rb.configure(text_color=TEXT_DIM)
        self._explanation_frame.pack(fill="x", padx=14, pady=(6, 6))

    def restore_answer(self, idx: int) -> None:
        """Silently restore a previously selected answer when re-spawning a recycled card."""
        if self._var is not None:
            self._var.set(idx)

    def mark_answered(self) -> None:
        """Prevent on_answered callback from firing again on a restored card."""
        self._answered = True

    # ── Internal ──────────────────────────────────────────────────────────────

    def _handle_select(self, idx: int):
        if self._answered:
            return
        if self._on_answered is not None:
            self._answered = True
            self.show_correction(self._correct_index)
            self._on_answered(idx)
