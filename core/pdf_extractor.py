from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import fitz  # PyMuPDF


@dataclass
class ExtractionResult:
    txt_path: str
    slide_count: int
    image_only_slides: list[int]
    warnings: list[str]


class PdfExtractor:
    def extract(
        self,
        pdf_path: str,
        course_path: str,
        force: bool = False,
        progress_cb: Callable[[int, int], None] | None = None,
    ) -> ExtractionResult:
        stem = Path(pdf_path).stem
        output_dir = Path(course_path) / "02_EXTRACTION"
        output_dir.mkdir(parents=True, exist_ok=True)

        txt_path = output_dir / f"{stem}.txt"
        if txt_path.exists() and not force:
            raise FileExistsError(str(txt_path))

        doc = fitz.open(pdf_path)
        total = len(doc)

        image_only_slides: list[int] = []
        warnings: list[str] = []
        blocks: list[str] = []

        for idx in range(total):
            n = idx + 1
            page = doc[idx]
            text = page.get_text("text").strip()

            if text:
                block = f"START SLIDE {n}\n{text}\nSTOP SLIDE {n}"
            else:
                assets_dir = output_dir / "assets" / stem
                assets_dir.mkdir(parents=True, exist_ok=True)
                png_path = assets_dir / f"slide_{n}.png"

                pixmap = page.get_pixmap(dpi=150)
                pixmap.save(str(png_path))

                warning_msg = f"Slide {n} is image-only — PNG exported to {png_path}"
                image_only_slides.append(n)
                warnings.append(warning_msg)

                block = (
                    f"START SLIDE {n}\n"
                    f"# WARNING: Slide {n} is image-only — PNG exported\n"
                    f"STOP SLIDE {n}"
                )

            blocks.append(block)

            if progress_cb is not None:
                progress_cb(n, total)

        doc.close()

        txt_path.write_text("\n\n".join(blocks), encoding="utf-8")

        return ExtractionResult(
            txt_path=str(txt_path),
            slide_count=total,
            image_only_slides=image_only_slides,
            warnings=warnings,
        )
