from abc import ABC, abstractmethod
from typing import Optional
import customtkinter as ctk

from core.models import ShuffledQuestion


class QuestionRenderer(ABC):
    @abstractmethod
    def render(self, parent: ctk.CTkScrollableFrame, sq: ShuffledQuestion) -> ctk.CTkFrame:
        """Render question card into parent. Return the card frame."""

    @abstractmethod
    def get_answer(self) -> Optional[int]:
        """Return selected option index, or None if unanswered."""

    @abstractmethod
    def show_correction(self, correct_index: int) -> None:
        """Apply green/red visual correction. Called after user clicks Corriger."""
