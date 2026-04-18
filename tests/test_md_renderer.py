# tests/test_md_renderer.py
from pathlib import Path
import customtkinter as ctk
from core.md_reader import MdReader
from ui.md_renderer import MdRenderer

SAMPLE = """\
# Summary — test
> Source: test.txt | Slides: 1 | Generated: 2026-04-16

## Slide 1 — Introduction
- idée 1
> **Definition:** terme — définition

## Slide 2 — Suite
- point B
"""

def _setup(tmp_path, content=SAMPLE):
    root = ctk.CTk()
    root.withdraw()
    f = tmp_path / "test.md"
    f.write_text(content, encoding="utf-8")
    nf = MdReader().parse(f)
    tb = ctk.CTkTextbox(root, width=600, height=400)
    tb.pack()
    return root, nf, tb


def _teardown(root):
    root.update()
    root.destroy()


def test_render_inserts_content(tmp_path):
    root, nf, tb = _setup(tmp_path)
    renderer = MdRenderer(tb, resolve_wikilink=lambda n: None)
    renderer.render(nf)
    text = tb.get("1.0", "end")
    assert "Summary" in text
    assert "Introduction" in text
    assert "idée 1" in text
    _teardown(root)


def test_render_returns_section_indices(tmp_path):
    root, nf, tb = _setup(tmp_path)
    renderer = MdRenderer(tb, resolve_wikilink=lambda n: None)
    indices = renderer.render(nf)
    assert 1 in indices
    assert 2 in indices
    _teardown(root)


def test_wikilink_tag_created(tmp_path):
    root, nf, tb = _setup(
        tmp_path,
        SAMPLE.replace("- idée 1", "- voir [[autrenote]]"),
    )
    renderer = MdRenderer(tb, resolve_wikilink=lambda n: None)
    renderer.render(nf)
    tags = tb._textbox.tag_names()
    assert any("wiki_" in t for t in tags)
    _teardown(root)
