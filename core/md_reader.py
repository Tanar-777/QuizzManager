# core/md_reader.py
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class SlideSection:
    number: int
    title: str
    raw_lines: list[str]   # inclut la ligne "## Slide N — titre"
    start_line: int        # index 0 dans le fichier


@dataclass
class NoteFile:
    path: Path
    stem: str
    course_path: str
    header_lines: list[str]
    sections: list[SlideSection]


_SLIDE_RE = re.compile(r"^## Slide (\d+)\s*[—-]\s*(.+)$")
_NOTE_PREFIX = "> 📝 **Note personnelle :**"


class MdReader:

    def scan_course(self, course_path: str) -> list[Path]:
        """Retourne tous les .md dans {course_path}/03_COURS/."""
        d = Path(course_path) / "03_COURS"
        if not d.exists():
            return []
        return sorted(d.glob("*.md"))

    def parse(self, md_path: Path) -> NoteFile:
        """Parse un fichier .md en NoteFile avec sections SlideSection."""
        lines = md_path.read_text(encoding="utf-8").splitlines()
        header: list[str] = []
        sections: list[SlideSection] = []
        current: SlideSection | None = None

        for i, line in enumerate(lines):
            m = _SLIDE_RE.match(line)
            if m:
                if current is not None:
                    sections.append(current)
                current = SlideSection(
                    number=int(m.group(1)),
                    title=m.group(2).strip(),
                    raw_lines=[line],
                    start_line=i,
                )
            elif current is None:
                header.append(line)
            else:
                current.raw_lines.append(line)

        if current is not None:
            sections.append(current)

        return NoteFile(
            path=md_path,
            stem=md_path.stem,
            course_path=str(md_path.parent.parent),
            header_lines=header,
            sections=sections,
        )

    def append_note(self, md_path: Path, section_number: int, note_text: str) -> None:
        """Insère ou remplace la note personnelle d'une section dans le fichier .md."""
        nf = self.parse(md_path)
        lines = md_path.read_text(encoding="utf-8").splitlines()

        target = next((s for s in nf.sections if s.number == section_number), None)
        if target is None:
            raise ValueError(f"Section {section_number} introuvable dans {md_path.name}")

        by_line = sorted(nf.sections, key=lambda s: s.start_line)
        pos = next(i for i, s in enumerate(by_line) if s.number == section_number)
        end = by_line[pos + 1].start_line if pos + 1 < len(by_line) else len(lines)

        # Retirer toute note existante dans cette section
        section_lines = [l for l in lines[target.start_line:end]
                         if not l.startswith(_NOTE_PREFIX)]
        lines[target.start_line:end] = section_lines
        insert_at = target.start_line + len(section_lines)

        lines.insert(insert_at, f"{_NOTE_PREFIX} {note_text}")
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
