# tests/test_md_reader.py
from pathlib import Path
from core.md_reader import MdReader, NoteFile, SlideSection

SAMPLE = """\
# Summary — test
> Source: test.txt | Slides: 2 | Generated: 2026-04-16

## Slide 1 — Introduction
- idée 1
- idée 2
> **Definition:** terme — définition

## Slide 2 — Développement
- point A
"""

def test_parse_sections(tmp_path):
    f = tmp_path / "test.md"
    f.write_text(SAMPLE, encoding="utf-8")
    nf = MdReader().parse(f)
    assert isinstance(nf, NoteFile)
    assert nf.stem == "test"
    assert len(nf.sections) == 2
    assert nf.sections[0].number == 1
    assert nf.sections[0].title == "Introduction"
    assert nf.sections[1].number == 2

def test_scan_course(tmp_path):
    (tmp_path / "03_COURS").mkdir()
    (tmp_path / "03_COURS" / "a.md").write_text("# a", encoding="utf-8")
    (tmp_path / "03_COURS" / "b.md").write_text("# b", encoding="utf-8")
    paths = MdReader().scan_course(str(tmp_path))
    assert len(paths) == 2

def test_scan_course_missing_dir(tmp_path):
    paths = MdReader().scan_course(str(tmp_path))
    assert paths == []

def test_append_note_position(tmp_path):
    f = tmp_path / "test.md"
    f.write_text(SAMPLE, encoding="utf-8")
    MdReader().append_note(f, section_number=1, note_text="Ma note")
    content = f.read_text(encoding="utf-8")
    assert content.index("> 📝 **Note personnelle :**") < content.index("## Slide 2")
    assert "Ma note" in content

def test_append_note_replaces_existing(tmp_path):
    f = tmp_path / "test.md"
    f.write_text(SAMPLE, encoding="utf-8")
    reader = MdReader()
    reader.append_note(f, 1, "Première note")
    reader.append_note(f, 1, "Note mise à jour")
    content = f.read_text(encoding="utf-8")
    assert content.count("> 📝 **Note personnelle :**") == 1
    assert "Note mise à jour" in content
    assert "Première note" not in content
