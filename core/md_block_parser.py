# core/md_block_parser.py
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class SlideBlock:
    number: int
    title: str
    raw_markdown: str
    inner_blocks: list = None  # pre-parsed in background by BlockParser.parse()


@dataclass
class CalloutBlock:
    callout_type: str   # "note" | "tip" | "warning" | "definition" | "important"
    title: str
    body: str
    raw_markdown: str
    source: str         # "native" | "automap"


@dataclass
class TableBlock:
    headers: list[str]
    rows: list[list[str]]
    raw_markdown: str


@dataclass
class CodeBlock:
    language: str
    code: str
    raw_markdown: str


@dataclass
class ImageBlock:
    path: str
    alt: str
    raw_markdown: str


@dataclass
class ParagraphBlock:
    content: str
    raw_markdown: str


Block = SlideBlock | CalloutBlock | TableBlock | CodeBlock | ImageBlock | ParagraphBlock

_SLIDE_RE = re.compile(r"^## Slide (\d+) — (.+)$", re.MULTILINE)
_CODE_RE = re.compile(r"^```(\w*)\n(.*?)^```", re.MULTILINE | re.DOTALL)
_TABLE_ROW_RE = re.compile(r"^\|.+\|$", re.MULTILINE)
_TABLE_RE = re.compile(
    r"^(\|.+\|)\n\|[-| :]+\|\n((?:\|.+\|\n?)+)", re.MULTILINE
)
_OBSIDIAN_IMG_RE = re.compile(r"^!\[\[([^\]]+)\]\]$", re.MULTILINE)
_MD_IMG_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$", re.MULTILINE)
_NATIVE_CALLOUT_RE = re.compile(
    r"^> \[!(note|warning|caution|tip|hint|important)\](?:\s+(.+))?\n?((?:> .*\n?)*)",
    re.MULTILINE,
)
_DEF_RE = re.compile(
    r"^> \*\*(?:Definition|Définition):\*\*\s*(.+)$", re.MULTILINE
)
_NOTE_RE = re.compile(r"^> \*\*\[Note[^\]]*\]:\*\*\s*(.+)$", re.MULTILINE)
_TIP_RE = re.compile(r"^> \*\*\[\+\]:\*\*\s*(.+)$", re.MULTILINE)

_NATIVE_TYPE_MAP = {"caution": "warning", "hint": "tip"}


class BlockParser:
    def parse(self, text: str) -> list[SlideBlock]:
        """Split .md text into top-level SlideBlocks."""
        slides: list[SlideBlock] = []
        matches = list(_SLIDE_RE.finditer(text))
        for i, m in enumerate(matches):
            number = int(m.group(1))
            title = m.group(2).strip()
            start = m.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            raw = text[start:end].rstrip()
            slide = SlideBlock(number=number, title=title, raw_markdown=raw)
            slide.inner_blocks = self.parse_content(raw)
            slides.append(slide)
        return slides

    def parse_content(self, text: str) -> list[Block]:
        """Parse the inner content of a section into sub-blocks."""
        # Strip slide header if present
        if text.startswith("## Slide"):
            text = text.split("\n", 1)[1] if "\n" in text else ""

        blocks: list[Block] = []
        remaining = text.strip()

        while remaining:
            block, remaining = self._next_block(remaining)
            if block is not None:
                blocks.append(block)

        return blocks

    def _next_block(self, text: str) -> tuple[Block | None, str]:
        text = text.strip()
        if not text:
            return None, ""

        # Code block
        if text.startswith("```"):
            m = _CODE_RE.match(text)
            if m:
                raw = m.group(0)
                lang = m.group(1) or "text"
                code = m.group(2).rstrip("\n")
                return CodeBlock(language=lang, code=code, raw_markdown=raw), text[m.end():]

        # Table
        if text.startswith("|"):
            m = _TABLE_RE.match(text)
            if m:
                raw = m.group(0)
                headers = [h.strip() for h in m.group(1).split("|") if h.strip()]
                rows = [
                    [c.strip() for c in row.split("|") if c.strip()]
                    for row in m.group(2).strip().splitlines()
                    if row.strip()
                ]
                return TableBlock(headers=headers, rows=rows, raw_markdown=raw), text[m.end():]

        # Obsidian image
        if text.startswith("![["):
            m = _OBSIDIAN_IMG_RE.match(text)
            if m:
                raw = m.group(0)
                path = m.group(1)
                alt = path.rsplit(".", 1)[0]
                return ImageBlock(path=path, alt=alt, raw_markdown=raw), text[m.end():]

        # Standard markdown image
        if text.startswith("!["):
            m = _MD_IMG_RE.match(text)
            if m:
                raw = m.group(0)
                return ImageBlock(path=m.group(2), alt=m.group(1), raw_markdown=raw), text[m.end():]

        # Blockquote — callout or definition/note/tip automap
        if text.startswith("> "):
            # Native callout: > [!type]
            m = _NATIVE_CALLOUT_RE.match(text)
            if m:
                raw = m.group(0)
                ctype = _NATIVE_TYPE_MAP.get(m.group(1), m.group(1))
                title = m.group(2) or ""
                body = "\n".join(
                    line[2:] if line.startswith("> ") else line
                    for line in m.group(3).splitlines()
                ).strip()
                return (
                    CalloutBlock(callout_type=ctype, title=title, body=body,
                                 raw_markdown=raw, source="native"),
                    text[m.end():],
                )
            # Definition automap
            m = _DEF_RE.match(text)
            if m:
                raw = m.group(0)
                return (
                    CalloutBlock(callout_type="definition", title="", body=m.group(1),
                                 raw_markdown=raw, source="automap"),
                    text[m.end():],
                )
            # Note automap
            m = _NOTE_RE.match(text)
            if m:
                raw = m.group(0)
                return (
                    CalloutBlock(callout_type="note", title="", body=m.group(1),
                                 raw_markdown=raw, source="automap"),
                    text[m.end():],
                )
            # Tip automap
            m = _TIP_RE.match(text)
            if m:
                raw = m.group(0)
                return (
                    CalloutBlock(callout_type="tip", title="", body=m.group(1),
                                 raw_markdown=raw, source="automap"),
                    text[m.end():],
                )

        # Paragraph: consume until next recognisable block
        lines = text.splitlines(keepends=True)
        para_lines: list[str] = []
        for i, line in enumerate(lines):
            stripped = line.lstrip()
            is_boundary = (
                stripped.startswith("```")
                or stripped.startswith("|")
                or stripped.startswith("![[")
                or stripped.startswith("![")
                or stripped.startswith("> [!")
                or stripped.startswith("> **Definition")
                or stripped.startswith("> **Définition")
                or stripped.startswith("> **[Note")
                or stripped.startswith("> **[+]")
                or stripped.startswith("## Slide")
            )
            if is_boundary and para_lines:
                break
            para_lines.append(line)

        raw = "".join(para_lines)
        content = raw.strip()
        remaining = text[len(raw):]
        return ParagraphBlock(content=content, raw_markdown=raw), remaining
