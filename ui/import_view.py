# ui/import_view.py
"""
ImportView — placeholder main-area panel shown in "Import" mode.

Displays a brief instruction to use the sidebar's "Ouvrir un dossier cours"
button. Also exposes refresh_courses() for AppWindow to call when switching
into this mode.
"""
from __future__ import annotations

import customtkinter as ctk

from ui.theme import (
    BG_APP, TEXT_SECONDARY, TEXT_DIM,
    FONT_TITLE, FONT_SMALL,
)


class ImportView(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        kwargs.setdefault("fg_color", BG_APP)
        super().__init__(parent, **kwargs)
        self._build()

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.grid(row=0, column=0)

        ctk.CTkLabel(
            container,
            text="Importer un cours",
            font=FONT_TITLE,
            text_color=TEXT_SECONDARY,
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            container,
            text='Cliquez sur "+ Ouvrir un dossier cours" dans la barre latérale\n'
                 "pour connecter un dossier cours.",
            font=FONT_SMALL,
            text_color=TEXT_DIM,
            justify="center",
        ).pack()

    # ── Public API ────────────────────────────────────────────────────────────

    def refresh_courses(self) -> None:
        """Called by AppWindow when switching to import mode. No-op for now."""
        pass
