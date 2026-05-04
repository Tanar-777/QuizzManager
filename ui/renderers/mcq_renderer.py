import tkinter as tk
from typing import Callable, Optional

import customtkinter as ctk

from core.models import ShuffledQuestion
from ui.renderers.base import QuestionRenderer
from ui.theme import (
    BG_CARD, BG_OPTION, BG_EXPLAIN,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_OPTION, TEXT_EXPLAIN,
    ACCENT_RADIO,
    DIFF_COLORS,
    CORRECT_BG, CORRECT_TEXT, WRONG_BG, WRONG_TEXT, TEXT_DIM,
    FONT_BODY, FONT_OPTION, FONT_SMALL,
)


class MCQRenderer(QuestionRenderer):
    def __init__(self):
        self._option_rows: list[tuple] = []   # (tk.Frame, tk.Label indicator, tk.Label text)
        self._options: list[str] = []
        self._correct_index: int = -1
        self._selected: int = -1
        self._on_answered: Optional[Callable] = None
        self._answered: bool = False
        self._explanation_frame: Optional[ctk.CTkFrame] = None

    def render(
        self,
        parent,
        sq: ShuffledQuestion,
        on_answered: Optional[Callable[[int], None]] = None,
    ) -> ctk.CTkFrame:
        q = sq.question
        self._option_rows = []
        self._options = sq.shuffled_options
        self._correct_index = sq.correct_index
        self._on_answered = on_answered
        self._answered = False
        self._selected = -1

        diff_color = DIFF_COLORS.get(q.difficulty, TEXT_SECONDARY)

        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=8,
                            border_width=2, border_color=diff_color)

        # Header (plain tk — 10× faster than CTkLabel)
        header = tk.Frame(card, bg=BG_CARD)
        header.pack(fill="x", padx=14, pady=(12, 0))
        tk.Label(header, text=q.topic, fg=TEXT_SECONDARY, bg=BG_CARD,
                 font=FONT_SMALL, anchor="w").pack(side="left")
        tk.Label(header, text=q.difficulty, fg=diff_color, bg=BG_CARD,
                 font=(*FONT_SMALL[:2], "bold"), anchor="e").pack(side="right")

        # Question text (plain tk)
        tk.Label(
            card, text=q.question,
            fg=TEXT_PRIMARY, bg=BG_CARD, font=FONT_BODY,
            wraplength=580, justify="left", anchor="w",
        ).pack(anchor="w", padx=14, pady=(8, 10))

        # Option rows (plain tk, clickable)
        for i, opt in enumerate(sq.shuffled_options):
            row = tk.Frame(card, bg=BG_OPTION)
            row.pack(fill="x", padx=14, pady=2)
            indicator = tk.Label(row, text="○", bg=BG_OPTION, fg=TEXT_DIM,
                                 font=FONT_SMALL, cursor="hand2")
            indicator.pack(side="left", padx=(8, 4), pady=6)
            text_lbl = tk.Label(row, text=opt, bg=BG_OPTION, fg=TEXT_OPTION,
                                font=FONT_OPTION, justify="left", anchor="w",
                                wraplength=520, cursor="hand2")
            text_lbl.pack(side="left", fill="x", expand=True, pady=6, padx=(0, 8))
            for w in (row, indicator, text_lbl):
                w.bind("<Button-1>", lambda e, i=i: self._handle_select(i))
            self._option_rows.append((row, indicator, text_lbl))

        # Explanation (hidden until correction, CTkFrame kept for styled background)
        self._explanation_frame = ctk.CTkFrame(card, fg_color=BG_EXPLAIN, corner_radius=5)
        tk.Label(
            self._explanation_frame,
            text=f"💡 {q.explanation}",
            fg=TEXT_EXPLAIN, bg=BG_EXPLAIN, font=FONT_SMALL,
            wraplength=560, justify="left", anchor="w",
        ).pack(padx=10, pady=8, anchor="w")

        ctk.CTkFrame(card, fg_color="transparent", height=6).pack()

        return card

    def get_answer(self) -> Optional[int]:
        return self._selected if self._selected >= 0 else None

    def show_correction(self, correct_index: int) -> None:
        chosen = self._selected
        for i, (row, indicator, text_lbl) in enumerate(self._option_rows):
            if i == correct_index:
                row.configure(bg=CORRECT_BG)
                indicator.configure(bg=CORRECT_BG, fg=CORRECT_TEXT, text="✓")
                text_lbl.configure(bg=CORRECT_BG, fg=CORRECT_TEXT,
                                   text=f"✓ {self._options[i]}")
            elif i == chosen and chosen != correct_index:
                row.configure(bg=WRONG_BG)
                indicator.configure(bg=WRONG_BG, fg=WRONG_TEXT, text="✗")
                text_lbl.configure(bg=WRONG_BG, fg=WRONG_TEXT,
                                   text=f"✗ {self._options[i]}")
            else:
                indicator.configure(fg=TEXT_DIM)
                text_lbl.configure(fg=TEXT_DIM)
        if self._explanation_frame:
            self._explanation_frame.pack(fill="x", padx=14, pady=(6, 6))

    # ── Internal ──────────────────────────────────────────────────────────────

    def _handle_select(self, idx: int) -> None:
        if self._answered:
            return
        self._selected = idx
        for i, (row, indicator, text_lbl) in enumerate(self._option_rows):
            if i == idx:
                indicator.configure(text="●", fg=ACCENT_RADIO)
                text_lbl.configure(fg=TEXT_PRIMARY)
            else:
                indicator.configure(text="○", fg=TEXT_DIM)
                text_lbl.configure(fg=TEXT_DIM)
        if self._on_answered is not None:
            self._answered = True
            self.show_correction(self._correct_index)
            self._on_answered(idx)
