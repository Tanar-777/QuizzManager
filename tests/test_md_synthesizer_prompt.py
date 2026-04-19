import re
from unittest.mock import MagicMock
from core.md_synthesizer import MdSynthesizer

SLIDE_TXT = "START SLIDE 1\nSome content\nSTOP SLIDE 1\n"


def _write_txt(tmp_path, content):
    p = tmp_path / "01_EXTRACTION" / "test.txt"
    p.parent.mkdir(parents=True)
    p.write_text(content, encoding="utf-8")
    return str(p)


def test_custom_prompt_is_used(tmp_path):
    txt_path = _write_txt(tmp_path, SLIDE_TXT)
    captured = []
    def fake_claude(prompt: str) -> str:
        captured.append(prompt)
        return "## Slide 1 — Title\n- point"

    synth = MdSynthesizer()
    synth.synthesize(
        txt_path=txt_path,
        course_path=str(tmp_path),
        claude_fn=fake_claude,
        force=True,
        synthesis_prompt="CUSTOM PROMPT {content}",
    )
    assert "CUSTOM PROMPT" in captured[0]


def test_default_prompt_used_when_none(tmp_path):
    txt_path = _write_txt(tmp_path, SLIDE_TXT)
    captured = []
    def fake_claude(prompt: str) -> str:
        captured.append(prompt)
        return "## Slide 1 — Title\n- point"

    synth = MdSynthesizer()
    synth.synthesize(
        txt_path=txt_path,
        course_path=str(tmp_path),
        claude_fn=fake_claude,
        force=True,
    )
    assert "Synthesize" in captured[0]
