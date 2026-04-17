# ui/md_renderer.py
from __future__ import annotations
import re
from pathlib import Path
from typing import Callable
import customtkinter as ctk
from core.md_reader import NoteFile
from ui.theme import (
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM,
    TEXT_EXPLAIN, TEXT_SCORE, ACCENT,
)

_INLINE_RE = re.compile(r"\*\*(.+?)\*\*|\[\[(.+?)\]\]")
_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


class MdRenderer:
    def __init__(
        self,
        textbox: ctk.CTkTextbox,
        resolve_wikilink: Callable[[str], Path | None],
    ) -> None:
        self._tb = textbox
        self._tw = textbox._textbox       # tkinter Text widget sous-jacent
        self._resolve = resolve_wikilink
        self._navigate: Callable[[Path], None] = lambda p: None
        self._init_tags()

    def set_navigate_callback(self, cb: Callable[[Path], None]) -> None:
        self._navigate = cb

    # ── Tags ──────────────────────────────────────────────────────────────────

    def _init_tags(self) -> None:
        tw = self._tw
        tw.tag_configure("h1",
            font=("Segoe UI", 16, "bold"), foreground=TEXT_PRIMARY)
        tw.tag_configure("h2",
            font=("Segoe UI", 13, "bold"), foreground=TEXT_EXPLAIN)
        tw.tag_configure("meta",
            font=("Segoe UI", 9, "italic"), foreground=TEXT_DIM)
        tw.tag_configure("bullet",
            font=("Segoe UI", 10), foreground=TEXT_SECONDARY,
            lmargin1=20, lmargin2=30)
        tw.tag_configure("blockquote",
            font=("Segoe UI", 10, "italic"), foreground=TEXT_DIM,
            lmargin1=16, lmargin2=16)
        tw.tag_configure("note_personal",
            font=("Segoe UI", 10, "italic"), foreground=TEXT_SCORE,
            lmargin1=16, lmargin2=16)
        tw.tag_configure("body",
            font=("Segoe UI", 10), foreground=TEXT_SECONDARY)
        tw.tag_configure("bold_inline",
            font=("Segoe UI", 10, "bold"), foreground=TEXT_PRIMARY)
        tw.tag_configure("image_ref",
            font=("Segoe UI", 9, "italic"), foreground=TEXT_DIM)

    # ── Render ────────────────────────────────────────────────────────────────

    def render(self, note_file: NoteFile) -> dict[int, str]:
        """Rend le NoteFile dans le textbox.
        Retourne {section_number: text_index} pour positionner les boutons '+'.
        """
        tw = self._tw
        tw.configure(state="normal")
        tw.delete("1.0", "end")

        for line in note_file.header_lines:
            if line.startswith("# "):
                tw.insert("end", line[2:] + "\n", "h1")
            elif line.startswith("> "):
                tw.insert("end", line[2:] + "\n", "meta")
        tw.insert("end", "\n")

        indices: dict[int, str] = {}
        for section in note_file.sections:
            indices[section.number] = tw.index("end")
            tw.insert("end", f"Slide {section.number} — {section.title}\n", "h2")
            for line in section.raw_lines[1:]:
                self._render_line(line)
            tw.insert("end", "\n")

        tw.configure(state="disabled")
        return indices

    # ── Rendu ligne par ligne ─────────────────────────────────────────────────

    def _render_line(self, line: str) -> None:
        if line.startswith("- "):
            self._inline("• " + line[2:], "bullet")
        elif line.startswith("> 📝"):
            self._inline(line[2:], "note_personal")
        elif line.startswith("> "):
            self._inline(line[2:], "blockquote")
        elif _IMG_RE.search(line):
            m = _IMG_RE.search(line)
            self._tw.insert("end", f"[image : {m.group(1) or m.group(2)}]\n", "image_ref")
        elif line.strip():
            self._inline(line, "body")

    def _inline(self, text: str, base: str) -> None:
        """Insère du texte avec détection du gras `**...**` et des wiki-liens `[[...]]`."""
        tw = self._tw
        pos = 0
        for m in _INLINE_RE.finditer(text):
            if m.start() > pos:
                tw.insert("end", text[pos:m.start()], base)
            if m.group(1) is not None:                       # **gras**
                tw.insert("end", m.group(1), ("bold_inline", base))
            else:                                            # [[wiki]]
                name = m.group(2)
                tag = f"wiki_{name}"
                tw.tag_configure(tag, font=("Segoe UI", 10, "underline"),
                                 foreground=ACCENT)
                tw.tag_bind(tag, "<Button-1>",
                            lambda e, n=name: self._on_wiki(n))
                tw.tag_bind(tag, "<Enter>", lambda e: tw.configure(cursor="hand2"))
                tw.tag_bind(tag, "<Leave>", lambda e: tw.configure(cursor=""))
                tw.insert("end", name, tag)
            pos = m.end()
        tw.insert("end", text[pos:] + "\n", base)

    def _on_wiki(self, name: str) -> None:
        path = self._resolve(name)
        if path is not None:
            self._navigate(path)
