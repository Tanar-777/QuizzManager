# ui/note_search.py
from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from ui.theme import BG_SIDEBAR, BG_CARD, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, ACCENT, ACCENT_HOVER, SIDEBAR_HOVER, FONT_SMALL, FONT_TINY


class NoteSearch(ctk.CTkFrame):
    """Ctrl+F search overlay. Place() it on top of NoteView's content area."""

    def __init__(
        self,
        parent,
        on_navigate: Callable[[int], None],
        on_close: Callable[[], None],
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_SIDEBAR)
        kwargs.setdefault("corner_radius", 6)
        super().__init__(parent, **kwargs)
        self._on_navigate = on_navigate
        self._on_close = on_close
        self._matches: list[int] = []
        self._current = 0
        self._build()

    def _build(self) -> None:
        self.columnconfigure(1, weight=1)

        self._entry = ctk.CTkEntry(
            self, placeholder_text="Rechercher...",
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
            width=200,
        )
        self._entry.grid(row=0, column=0, padx=(8, 4), pady=6, sticky="ew")
        self._entry.bind("<Return>", lambda _e: self._step(1))
        self._entry.bind("<KeyRelease>", lambda _e: self._search())

        self._counter = ctk.CTkLabel(
            self, text="", text_color=TEXT_DIM, font=FONT_TINY, width=50,
        )
        self._counter.grid(row=0, column=1, padx=4)

        ctk.CTkButton(
            self, text="^", width=28, font=FONT_SMALL,
            fg_color="transparent", hover_color="#2d3448",
            command=lambda: self._step(-1),
        ).grid(row=0, column=2, padx=2)

        ctk.CTkButton(
            self, text="v", width=28, font=FONT_SMALL,
            fg_color="transparent", hover_color="#2d3448",
            command=lambda: self._step(1),
        ).grid(row=0, column=3, padx=2)

        ctk.CTkButton(
            self, text="X", width=28, font=FONT_SMALL,
            fg_color="transparent", hover_color="#2d3448",
            command=self._close,
        ).grid(row=0, column=4, padx=(2, 8))

    def open(self, widgets: list) -> None:
        self._widgets = widgets
        self.lift()
        self._entry.focus_set()

    def _search(self) -> None:
        query = self._entry.get().strip().lower()
        self._matches = []
        if not query or not hasattr(self, "_widgets"):
            self._counter.configure(text="")
            return
        for idx, w in enumerate(self._widgets):
            block = getattr(w, "_block", w)  # SlideBlock has raw_markdown directly; _BaseWidget has _block.raw_markdown
            if block and query in getattr(block, "raw_markdown", "").lower():
                self._matches.append(idx)
        total = len(self._matches)
        if total == 0:
            self._counter.configure(text="0 / 0")
            return
        self._current = 0
        self._counter.configure(text=f"1 / {total}")
        self._on_navigate(self._matches[0])

    def _step(self, direction: int) -> None:
        if not self._matches:
            return
        self._current = (self._current + direction) % len(self._matches)
        self._counter.configure(text=f"{self._current + 1} / {len(self._matches)}")
        self._on_navigate(self._matches[self._current])

    def _close(self) -> None:
        self._on_close()
