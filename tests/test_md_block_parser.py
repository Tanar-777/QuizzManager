# tests/test_md_block_parser.py
from core.md_block_parser import BlockParser, SlideBlock, CalloutBlock, CodeBlock, TableBlock, ImageBlock, ParagraphBlock

SAMPLE_MD = """\
# Summary — test
> Source: test.txt | Slides: 3 | Generated: 2026-04-19

## Slide 1 — Introduction
- Bullet 1
- Bullet 2

## Slide 2 — Définitions
> **Definition:** terme — une définition importante

## Slide 3 — Code
```python
x = 1
```
"""

CONTENT_MIXED = """\
- Bullet point
> **Definition:** foo — bar
```bash
echo hello
```
| A | B |
|---|---|
| 1 | 2 |
![[image.png]]
Texte normal.
"""

def test_parse_returns_slide_blocks():
    parser = BlockParser()
    blocks = parser.parse(SAMPLE_MD)
    assert len(blocks) == 3
    assert all(isinstance(b, SlideBlock) for b in blocks)

def test_slide_numbers_and_titles():
    parser = BlockParser()
    blocks = parser.parse(SAMPLE_MD)
    assert blocks[0].number == 1
    assert blocks[0].title == "Introduction"
    assert blocks[1].number == 2
    assert blocks[1].title == "Définitions"
    assert blocks[2].number == 3
    assert blocks[2].title == "Code"

def test_slide_raw_markdown_starts_with_header():
    parser = BlockParser()
    blocks = parser.parse(SAMPLE_MD)
    assert blocks[0].raw_markdown.startswith("## Slide 1 — Introduction")

def test_parse_empty_returns_empty():
    assert BlockParser().parse("") == []

def test_parse_no_slides_returns_empty():
    assert BlockParser().parse("# Header\nSome text") == []

def test_parse_content_definition_callout():
    parser = BlockParser()
    blocks = parser.parse_content("> **Definition:** terme — def")
    assert len(blocks) == 1
    assert isinstance(blocks[0], CalloutBlock)
    assert blocks[0].callout_type == "definition"
    assert blocks[0].source == "automap"

def test_parse_content_native_callout():
    parser = BlockParser()
    blocks = parser.parse_content("> [!warning]\n> Be careful")
    assert len(blocks) == 1
    b = blocks[0]
    assert isinstance(b, CalloutBlock)
    assert b.callout_type == "warning"
    assert b.source == "native"

def test_parse_content_code_block():
    parser = BlockParser()
    blocks = parser.parse_content("```python\nprint('hi')\n```")
    assert len(blocks) == 1
    b = blocks[0]
    assert isinstance(b, CodeBlock)
    assert b.language == "python"
    assert "print('hi')" in b.code

def test_parse_content_table():
    parser = BlockParser()
    blocks = parser.parse_content("| A | B |\n|---|---|\n| 1 | 2 |")
    assert len(blocks) == 1
    b = blocks[0]
    assert isinstance(b, TableBlock)
    assert b.headers == ["A", "B"]
    assert b.rows == [["1", "2"]]

def test_parse_content_obsidian_image():
    parser = BlockParser()
    blocks = parser.parse_content("![[architecture.png]]")
    assert len(blocks) == 1
    b = blocks[0]
    assert isinstance(b, ImageBlock)
    assert b.path == "architecture.png"

def test_parse_content_paragraph():
    parser = BlockParser()
    blocks = parser.parse_content("Simple text paragraph.")
    assert len(blocks) == 1
    assert isinstance(blocks[0], ParagraphBlock)

def test_parse_content_note_automap():
    parser = BlockParser()
    blocks = parser.parse_content("> **[Note - 2026-04-19]:** Some note")
    assert len(blocks) == 1
    b = blocks[0]
    assert isinstance(b, CalloutBlock)
    assert b.callout_type == "note"
    assert b.source == "automap"

def test_parse_content_tip_automap():
    parser = BlockParser()
    blocks = parser.parse_content("> **[+]:** A tip")
    assert len(blocks) == 1
    b = blocks[0]
    assert isinstance(b, CalloutBlock)
    assert b.callout_type == "tip"
