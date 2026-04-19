from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Callable

MAX_SIZE_BYTES = 100 * 1024  # 100 KB


@dataclass
class SynthesisResult:
    md_path: str
    slide_count: int
    image_only_count: int


class LargeFileWarning(Exception):
    """Levée si le .txt dépasse MAX_SIZE_BYTES. Attribut size_kb (int)."""

    def __init__(self, size_kb: int) -> None:
        super().__init__(f"Input file is {size_kb} KB")
        self.size_kb = size_kb


def stub_claude_fn(prompt: str) -> str:
    """Placeholder jusqu'à connexion du module Claude."""
    match = re.search(r"Slide (\d+)", prompt)
    n = match.group(1) if match else "?"
    return f"## Slide {n} — [synthèse en attente]\n> *Module Claude non connecté.*\n"


_DEFAULT_SYNTHESIS_PROMPT = (
    "Synthesize the following course slide content into structured markdown.\n"
    "Write a concise title (max 8 words), bullet points for key ideas, and\n"
    "> **Definition:** blocks for important terms explicitly defined.\n"
    "Output format:\n"
    "## Slide {N} — [title]\n"
    "- key idea 1\n"
    "- key idea 2\n"
    "> **Definition:** term — definition\n"
    "\n"
    "Slide content:\n{content}"
)


class MdSynthesizer:
    def synthesize(
        self,
        txt_path: str,
        course_path: str,
        claude_fn: Callable[[str], str],
        force: bool = False,
        progress_cb: Callable[[int, int], None] | None = None,
        synthesis_prompt: str | None = None,
    ) -> SynthesisResult:
        txt = Path(txt_path)
        stem = txt.stem

        md_path = Path(course_path) / "03_COURS" / f"{stem}.md"
        md_path.parent.mkdir(parents=True, exist_ok=True)

        if md_path.exists() and not force:
            raise FileExistsError(str(md_path))

        raw = txt.read_bytes()
        if len(raw) > MAX_SIZE_BYTES:
            raise LargeFileWarning(size_kb=len(raw) // 1024)

        content = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

        pattern = re.compile(
            r"START SLIDE (\d+)\n(.*?)\nSTOP SLIDE \1",
            re.DOTALL,
        )
        blocks = pattern.findall(content)
        total_slides = len(blocks)
        image_only_count = 0
        sections: list[str] = []

        for idx, (n, contenu) in enumerate(blocks, start=1):
            if "# WARNING: Slide" in contenu and "image-only" in contenu:
                image_only_count += 1
                section = (
                    f"## Slide {n} — [image-only, no text extracted]\n"
                    f"![Slide {n}](../02_EXTRACTION/assets/{stem}/slide_{n}.png)\n"
                    f"> Cette slide ne contient pas de texte extractible. Consulter le PDF original."
                )
            else:
                template = synthesis_prompt if synthesis_prompt else _DEFAULT_SYNTHESIS_PROMPT
                prompt = template.replace("{N}", n).replace("{content}", contenu)
                section = claude_fn(prompt)

            sections.append(section)

            if progress_cb is not None:
                progress_cb(idx, total_slides)

        today = date.today().strftime("%Y-%m-%d")
        header = (
            f"# Summary — {stem}\n"
            f"> Source: {stem}.txt | Slides: {total_slides} | Generated: {today}"
        )
        md_content = header + "\n\n" + "\n\n".join(sections) + "\n"

        md_path.write_text(md_content, encoding="utf-8")

        return SynthesisResult(
            md_path=str(md_path),
            slide_count=total_slides,
            image_only_count=image_only_count,
        )
