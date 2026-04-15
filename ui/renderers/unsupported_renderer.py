from typing import Optional
import customtkinter as ctk

from core.models import ShuffledQuestion
from ui.renderers.base import QuestionRenderer
from ui.theme import (
    BG_CARD, TEXT_SECONDARY, TEXT_DIM,
    FONT_BODY, FONT_SMALL, FONT_META,
)


class UnsupportedRenderer(QuestionRenderer):
    def render(self, parent: ctk.CTkScrollableFrame, sq: ShuffledQuestion, **kwargs) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=8)

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(12, 0))
        ctk.CTkLabel(header, text=sq.question.topic, text_color=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left")
        ctk.CTkLabel(header, text=sq.question.question_type, text_color=TEXT_DIM, font=FONT_SMALL).pack(side="right")

        ctk.CTkLabel(
            card, text=sq.question.question,
            text_color=TEXT_SECONDARY, font=FONT_BODY,
            wraplength=580, justify="left",
        ).pack(anchor="w", padx=14, pady=(8, 6))

        ctk.CTkLabel(
            card, text="Type de question pas encore supporté",
            text_color=TEXT_DIM, font=(*FONT_META[:2], "italic"),
        ).pack(padx=14, pady=(0, 14))

        return card

    def get_answer(self) -> Optional[int]:
        return None

    def show_correction(self, correct_index: int) -> None:
        pass
