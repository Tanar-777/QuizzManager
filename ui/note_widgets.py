# ui/note_widgets.py
from __future__ import annotations

import re
import threading
from pathlib import Path
from typing import Callable, TYPE_CHECKING

import tkinter as tk
import customtkinter as ctk

from core.md_block_parser import (
    Block, SlideBlock, CalloutBlock, TableBlock, CodeBlock, ImageBlock, ParagraphBlock,
)
from ui.theme import (
    BG_CARD, BG_APP, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM,
    ACCENT, FONT_SMALL, FONT_TINY, FONT_TITLE,
)

# ── Callout palette ───────────────────────────────────────────────────────────
_CALLOUT_STYLES = {
    "note":       {"border": "#4a9eff", "bg": "#1a2a3a", "icon": "i"},
    "tip":        {"border": "#3dba6f", "bg": "#1a2a1a", "icon": "+"},
    "warning":    {"border": "#f0b429", "bg": "#2a2010", "icon": "!"},
    "definition": {"border": "#9b59b6", "bg": "#1e1a2a", "icon": "D"},
    "important":  {"border": "#e05d5d", "bg": "#2a1a1a", "icon": "!"},
}
_DEFAULT_CALLOUT_STYLE = {"border": "#5a6680", "bg": "#1a1f2e", "icon": "*"}


class _BaseWidget(ctk.CTkFrame):
    """Shared contract for all note widgets."""

    def __init__(self, parent, block: Block, on_edit_start: Callable | None, **kwargs):
        super().__init__(parent, **kwargs)
        self._block = block
        self._on_edit_start = on_edit_start
        self._edit_box: ctk.CTkTextbox | None = None
        self._render_frame: ctk.CTkFrame | None = None
        self._on_exit_edit: Callable[[str], None] | None = None  # set externally by VirtualScroll

    def enter_edit_mode(self) -> None:
        if self._render_frame:
            self._render_frame.pack_forget()
        if self._on_edit_start:
            self._on_edit_start(self)
        self._edit_box = ctk.CTkTextbox(
            self, font=("Courier New", 11),
            fg_color="#111827", border_color="#2a3347", wrap="none",
        )
        self._edit_box.insert("1.0", self._block.raw_markdown)
        self._edit_box.pack(fill="both", expand=True, padx=4, pady=4)
        self._edit_box.bind("<FocusOut>", lambda _e: self.exit_edit_mode())

    def exit_edit_mode(self) -> str:
        if self._edit_box is None:
            return self._block.raw_markdown
        new_raw = self._edit_box.get("1.0", "end-1c")
        if self._on_exit_edit:
            self._on_exit_edit(new_raw)
        self._edit_box.destroy()
        self._edit_box = None
        return new_raw

    def highlight(self, ranges: list[tuple[int, int]]) -> None:
        pass  # overridden where meaningful


class SlideWidget(_BaseWidget):
    def __init__(
        self,
        parent,
        block: SlideBlock,
        on_edit_start: Callable | None = None,
        **kwargs,
    ):
        kwargs.setdefault("fg_color", "#1a2a3a")
        kwargs.setdefault("corner_radius", 6)
        super().__init__(parent, block=block, on_edit_start=on_edit_start, **kwargs)
        self._render_frame = self._build()

    # tag → (fg, bold_font)
    _CALLOUT_TAGS: dict[str, tuple[str, bool]] = {
        "note":       ("#4a9eff", True),
        "tip":        ("#3dba6f", True),
        "warning":    ("#f0b429", True),
        "definition": ("#9b59b6", True),
        "important":  ("#e05d5d", True),
    }
    _CALLOUT_ICONS: dict[str, str] = {
        "note": "ℹ", "tip": "✓", "warning": "⚠",
        "definition": "◆", "important": "!",
    }

    def _build(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x")

        # Header row: badge + title  (kept as CTk for visual quality)
        header = ctk.CTkFrame(frame, fg_color="#1e3a5f", corner_radius=4)
        header.pack(fill="x", padx=6, pady=(6, 2))

        ctk.CTkLabel(
            header,
            text=f" {self._block.number} ",
            fg_color="#7cb8e8",
            text_color="#111827",
            font=("Segoe UI", 9, "bold"),
            corner_radius=4,
        ).pack(side="left", padx=(6, 4), pady=4)

        ctk.CTkLabel(
            header,
            text=self._block.title,
            text_color=TEXT_PRIMARY,
            font=FONT_TITLE,
            anchor="w",
        ).pack(side="left", fill="x", expand=True, padx=(0, 6), pady=4)

        ctk.CTkFrame(frame, height=1, fg_color="#2a3a5a").pack(fill="x", padx=6)

        # Content: one native tk.Text widget instead of N CTkWidgets — ~10× faster
        inner_blocks = self._block.inner_blocks or []
        if inner_blocks:
            txt = tk.Text(
                frame,
                bg=BG_APP, fg=TEXT_SECONDARY,
                font=FONT_SMALL,
                wrap="word",
                relief="flat", borderwidth=0,
                padx=10, pady=6,
                cursor="arrow",
                spacing1=1, spacing3=3,
                state="normal",
            )
            # Style tags
            txt.tag_configure("code",
                              background="#2a2a4a", foreground="#c0c8e8",
                              font=("Courier New", 10), lmargin1=8, lmargin2=8)
            txt.tag_configure("lang", foreground=TEXT_DIM, font=FONT_TINY)
            txt.tag_configure("dim",  foreground=TEXT_DIM)
            for ctype, (fg, _) in self._CALLOUT_TAGS.items():
                txt.tag_configure(f"c_{ctype}",
                                  foreground=fg, font=("Segoe UI", 10, "bold"))

            total_lines = 0
            for block in inner_blocks:
                if isinstance(block, ParagraphBlock):
                    content = block.content.strip()
                    if content:
                        txt.insert("end", content + "\n")
                        total_lines += max(1, len(content) // 62) + 1
                elif isinstance(block, CalloutBlock):
                    tag = f"c_{block.callout_type}"
                    icon = self._CALLOUT_ICONS.get(block.callout_type, "•")
                    header_line = icon + (f" {block.title}" if block.title else "")
                    txt.insert("end", header_line + "  ", tag)
                    txt.insert("end", block.body + "\n")
                    total_lines += max(1, len(block.body) // 62) + 1
                elif isinstance(block, CodeBlock):
                    if block.language and block.language != "text":
                        txt.insert("end", block.language + "\n", "lang")
                        total_lines += 1
                    for line in block.code.splitlines():
                        txt.insert("end", line + "\n", "code")
                    total_lines += len(block.code.splitlines()) + 1
                elif isinstance(block, TableBlock):
                    all_rows = [block.headers] + block.rows
                    col_widths = [
                        max(len(str(r[c])) for r in all_rows if c < len(r))
                        for c in range(len(block.headers))
                    ]
                    for ri, row in enumerate(all_rows):
                        line = "  ".join(
                            str(cell).ljust(col_widths[ci])
                            for ci, cell in enumerate(row)
                        )
                        txt.insert("end", line + "\n", "lang" if ri == 0 else "")
                        if ri == 0:
                            txt.insert("end",
                                       "─" * min(60, sum(col_widths) + 2 * len(col_widths)) + "\n",
                                       "lang")
                    txt.insert("end", "\n")
                    total_lines += len(all_rows) + 2
                elif isinstance(block, ImageBlock):
                    txt.insert("end",
                               f"[Image: {block.alt or block.path}]\n", "dim")
                    total_lines += 1

            txt.configure(state="disabled", height=max(2, total_lines))
            txt.pack(fill="x", padx=6, pady=(4, 6))

        header.bind("<Button-1>", lambda _e: self.enter_edit_mode())
        return frame


class CalloutWidget(_BaseWidget):
    def __init__(
        self,
        parent,
        block: CalloutBlock,
        on_edit_start: Callable | None = None,
        **kwargs,
    ):
        style = _CALLOUT_STYLES.get(block.callout_type, _DEFAULT_CALLOUT_STYLE)
        kwargs.setdefault("fg_color", style["bg"])
        kwargs.setdefault("corner_radius", 4)
        super().__init__(parent, block=block, on_edit_start=on_edit_start, **kwargs)
        self._style = style
        self._render_frame = self._build()
        self.bind("<Button-1>", lambda _e: self.enter_edit_mode())

    def _build(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x")

        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(fill="x", padx=(4, 0))

        # Left color border
        ctk.CTkFrame(
            frame,
            width=3,
            fg_color=self._style["border"],
            corner_radius=0,
        ).place(relx=0, rely=0, relheight=1)

        # Icon + title
        title_text = (
            f"{self._style['icon']}  {self._block.title}"
            if self._block.title else self._style["icon"]
        )
        ctk.CTkLabel(
            inner,
            text=title_text,
            text_color=self._style["border"],
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        ).pack(fill="x", padx=(10, 4), pady=(4, 0))

        ctk.CTkLabel(
            inner,
            text=self._block.body,
            text_color=TEXT_SECONDARY,
            font=FONT_SMALL,
            anchor="w",
            justify="left",
            wraplength=480,
        ).pack(fill="x", padx=(10, 4), pady=(0, 4))

        return frame


class TableWidget(_BaseWidget):
    def __init__(
        self,
        parent,
        block: TableBlock,
        on_edit_start: Callable | None = None,
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_CARD)
        kwargs.setdefault("corner_radius", 4)
        super().__init__(parent, block=block, on_edit_start=on_edit_start, **kwargs)
        self._render_frame = self._build()
        self.bind("<Button-1>", lambda _e: self.enter_edit_mode())

    def _build(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x", padx=4, pady=4)

        for col_idx, header in enumerate(self._block.headers):
            frame.columnconfigure(col_idx, weight=1)
            ctk.CTkLabel(
                frame,
                text=header,
                text_color="#7cb8e8",
                font=("Segoe UI", 10, "bold"),
                fg_color="#1e3a5f",
                anchor="center",
            ).grid(row=0, column=col_idx, sticky="ew", padx=1, pady=1)

        for row_idx, row in enumerate(self._block.rows):
            bg = "#1a2535" if row_idx % 2 == 0 else "#151e2e"
            for col_idx, cell in enumerate(row):
                ctk.CTkLabel(
                    frame,
                    text=cell,
                    text_color=TEXT_SECONDARY,
                    font=FONT_SMALL,
                    fg_color=bg,
                    anchor="w",
                ).grid(row=row_idx + 1, column=col_idx, sticky="ew", padx=1, pady=1)

        return frame


class CodeWidget(_BaseWidget):
    def __init__(
        self,
        parent,
        block: CodeBlock,
        on_edit_start: Callable | None = None,
        **kwargs,
    ):
        kwargs.setdefault("fg_color", "#1a1a2e")
        kwargs.setdefault("corner_radius", 4)
        super().__init__(parent, block=block, on_edit_start=on_edit_start, **kwargs)
        self._render_frame = self._build()

    def _build(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x")

        if self._block.language and self._block.language != "text":
            ctk.CTkLabel(
                frame,
                text=self._block.language,
                text_color=TEXT_DIM,
                font=FONT_TINY,
                anchor="w",
            ).pack(fill="x", padx=8, pady=(4, 0))

        tb = ctk.CTkTextbox(
            frame,
            font=("Courier New", 11),
            fg_color="#2a2a4a",
            text_color="#c0c8e8",
            wrap="none",
            height=max(40, min(200, len(self._block.code.splitlines()) * 18)),
            state="normal",
        )
        tb.insert("1.0", self._block.code)
        tb.configure(state="disabled")
        tb.pack(fill="x", padx=6, pady=(2, 6))

        return frame


class ImageWidget(_BaseWidget):
    def __init__(
        self,
        parent,
        block: ImageBlock,
        on_edit_start: Callable | None = None,
        image_base_dir: Path | None = None,
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_CARD)
        kwargs.setdefault("corner_radius", 4)
        super().__init__(parent, block=block, on_edit_start=on_edit_start, **kwargs)
        self._image_base_dir = image_base_dir
        self._render_frame = self._build()

    def _build(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x")

        try:
            from PIL import Image as PILImage
            import customtkinter as ctk2

            img_path = (
                self._image_base_dir / self._block.path
                if self._image_base_dir
                else Path(self._block.path)
            )
            pil_img = PILImage.open(img_path)
            max_w = 500
            if pil_img.width > max_w:
                ratio = max_w / pil_img.width
                pil_img = pil_img.resize(
                    (max_w, int(pil_img.height * ratio)), PILImage.LANCZOS
                )
            ctk_img = ctk.CTkImage(pil_img, size=pil_img.size)
            ctk.CTkLabel(frame, image=ctk_img, text="").pack(padx=8, pady=4)
        except Exception:
            ctk.CTkLabel(
                frame,
                text=f"[Image : {self._block.path}]",
                text_color=TEXT_DIM,
                font=FONT_SMALL,
                anchor="w",
            ).pack(fill="x", padx=8, pady=4)

        if self._block.alt:
            ctk.CTkLabel(
                frame,
                text=self._block.alt,
                text_color=TEXT_DIM,
                font=FONT_TINY,
                anchor="center",
            ).pack(fill="x", padx=8, pady=(0, 4))

        return frame


_WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]+))?\]\]")
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ITALIC_RE = re.compile(r"\*(.+?)\*")


class ParagraphWidget(_BaseWidget):
    def __init__(
        self,
        parent,
        block: ParagraphBlock,
        on_edit_start: Callable | None = None,
        on_wikilink: Callable[[str, str], None] | None = None,
        **kwargs,
    ):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(parent, block=block, on_edit_start=on_edit_start, **kwargs)
        self._on_wikilink = on_wikilink
        self._render_frame = self._build()
        self.bind("<Button-1>", lambda _e: self.enter_edit_mode())

    def _build(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x")

        display = _WIKILINK_RE.sub(
            lambda m: m.group(3) or m.group(1), self._block.content
        )
        display = _BOLD_RE.sub(r"\1", display)
        display = _ITALIC_RE.sub(r"\1", display)

        ctk.CTkLabel(
            frame,
            text=display,
            text_color=TEXT_SECONDARY,
            font=FONT_SMALL,
            anchor="w",
            justify="left",
            wraplength=520,
        ).pack(fill="x", padx=4, pady=2)

        return frame


WIDGET_MAP: dict[type, type[_BaseWidget]] = {
    SlideBlock:     SlideWidget,
    CalloutBlock:   CalloutWidget,
    TableBlock:     TableWidget,
    CodeBlock:      CodeWidget,
    ImageBlock:     ImageWidget,
    ParagraphBlock: ParagraphWidget,
}
