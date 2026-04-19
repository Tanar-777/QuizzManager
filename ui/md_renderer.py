# ui/md_renderer.py
from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from core.md_block_parser import Block
from ui.note_widgets import WIDGET_MAP, _BaseWidget


def render(
    blocks: list[Block],
    container: ctk.CTkFrame,
    on_edit_start: Callable | None = None,
) -> list[_BaseWidget]:
    """Instantiate one widget per block and pack into container."""
    widgets: list[_BaseWidget] = []
    for block in blocks:
        widget_cls = WIDGET_MAP.get(type(block))
        if widget_cls is None:
            continue
        widget = widget_cls(container, block=block, on_edit_start=on_edit_start)
        widget.pack(fill="x", padx=4, pady=2)
        widgets.append(widget)
    return widgets
