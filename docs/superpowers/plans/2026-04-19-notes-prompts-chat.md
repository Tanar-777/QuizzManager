# QuizManager — Notes Obsidian, Gestion Prompts & Chat IA

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ajouter un module Notes style Obsidian avec parsing par blocs, une gestion centralisée des prompts LLM éditables depuis l'UI, et une modale de chat multi-tour IA pour la génération de notes personnelles par slide.

**Architecture:** 5 phases ordonnées avec dépendances strictes. Phase A (core testable) → Phase B (rendu Notes) → Phase C (UI Prompts) → Phase D (chat modal) → Phase E (câblage). `notes_view.py` est créé de zéro en une seule fois (Tasks 7+9) pour éviter les conflits entre les plans originaux. `get_system_prompt` est câblé via `PromptManager.load("Assistant notes")` — le fichier `prompts/notes_chat.md` est ajouté au registre (correction #1). La zone d'édition des prompts reste `CTkTextbox` définitivement (correction #3 : aucun `MarkdownEditorWidget` requis dans ce plan).

**Tech Stack:** customtkinter, pathlib, re, dataclasses, threading, httpx, pytest, Pillow (nouvelle dépendance)

---

## Carte des fichiers

| Fichier | Action | Responsabilité |
|---|---|---|
| `core/md_block_parser.py` | Créer | Parse .md → SlideBlock, CalloutBlock, etc. |
| `core/prompt_manager.py` | Créer | PROMPT_REGISTRY + load/save/reset_to_default |
| `core/llm_client.py` | Modifier | Ajouter `make_multi_turn_fn` |
| `core/md_synthesizer.py` | Modifier | Accepter `synthesis_prompt: str` en paramètre |
| `ui/note_widgets.py` | Créer | 6 classes CTkFrame (SlideWidget, CalloutWidget, etc.) |
| `ui/md_renderer.py` | Créer | Dispatcher léger → instancie un widget par bloc |
| `ui/note_search.py` | Créer | Overlay Ctrl+F avec navigation ↑↓ |
| `ui/notes_view.py` | Créer | Vue complète : TOC, breadcrumb, keyboard, chat modal |
| `ui/llm_settings_modal.py` | Modifier | CTkTabview + onglet Prompts |
| `ui/sidebar.py` | Modifier | Bouton Notes (3e mode) |
| `ui/app_window.py` | Modifier | NotesView + PromptManager + tous les callables |
| `ui/import_view.py` | Modifier | Passe le prompt de synthèse à MdSynthesizer |
| `prompts/defaults/synthesis.md` | Créer | Prompt synthesis par défaut |
| `prompts/defaults/question_generator.md` | Créer | Prompt question generator par défaut |
| `prompts/defaults/notes_chat.md` | Créer | Prompt assistant notes par défaut |
| `prompts/synthesis.md` | Créer | Prompt synthesis actif (éditable) |
| `prompts/question_generator.md` | Créer | Prompt question generator actif |
| `prompts/notes_chat.md` | Créer | Prompt assistant notes actif |
| `requirements.txt` | Modifier | Ajouter Pillow>=10.0.0 |
| `tests/test_md_block_parser.py` | Créer | Tests BlockParser |
| `tests/test_prompt_manager.py` | Créer | Tests PromptManager |
| `tests/test_llm_client_multi_turn.py` | Créer | Tests make_multi_turn_fn |

---

## Task 1 : BlockParser — `core/md_block_parser.py`

**Files:**
- Create: `core/md_block_parser.py`
- Create: `tests/test_md_block_parser.py`

- [ ] **Step 1 : Écrire les tests en échec**

```python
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
```

- [ ] **Step 2 : Lancer les tests — vérifier qu'ils échouent**

```
pytest tests/test_md_block_parser.py -v
```
Résultat attendu : `ImportError` ou `ModuleNotFoundError` sur `core.md_block_parser`.

- [ ] **Step 3 : Implémenter `core/md_block_parser.py`**

```python
# core/md_block_parser.py
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class SlideBlock:
    number: int
    title: str
    raw_markdown: str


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
            slides.append(SlideBlock(number=number, title=title, raw_markdown=raw))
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
```

- [ ] **Step 4 : Lancer les tests — vérifier qu'ils passent**

```
pytest tests/test_md_block_parser.py -v
```
Résultat attendu : tous les tests PASS.

- [ ] **Step 5 : Commit**

```bash
git add core/md_block_parser.py tests/test_md_block_parser.py
git commit -m "feat: add BlockParser for Obsidian-style .md parsing"
```

---

## Task 2 : PromptManager — `core/prompt_manager.py` + fichiers prompts

**Files:**
- Create: `core/prompt_manager.py`
- Create: `prompts/defaults/synthesis.md`
- Create: `prompts/defaults/question_generator.md`
- Create: `prompts/defaults/notes_chat.md`
- Create: `prompts/synthesis.md`
- Create: `prompts/question_generator.md`
- Create: `prompts/notes_chat.md`
- Create: `tests/test_prompt_manager.py`

- [ ] **Step 1 : Écrire les tests en échec**

```python
# tests/test_prompt_manager.py
from pathlib import Path
import pytest
from core.prompt_manager import PromptManager, PROMPT_REGISTRY


def _make_pm(tmp_path: Path) -> PromptManager:
    defaults = tmp_path / "defaults"
    defaults.mkdir()
    for filename in PROMPT_REGISTRY.values():
        (tmp_path / filename).write_text(f"active:{filename}", encoding="utf-8")
        (defaults / filename).write_text(f"default:{filename}", encoding="utf-8")
    return PromptManager(base_dir=tmp_path)


def test_registry_contains_required_keys():
    assert "Synthèse slides" in PROMPT_REGISTRY
    assert "Générateur de questions" in PROMPT_REGISTRY
    assert "Assistant notes" in PROMPT_REGISTRY


def test_list_prompts_returns_all_keys(tmp_path):
    pm = _make_pm(tmp_path)
    names = pm.list_prompts()
    assert set(names) == set(PROMPT_REGISTRY.keys())


def test_load_reads_active_file(tmp_path):
    pm = _make_pm(tmp_path)
    content = pm.load("Synthèse slides")
    assert content == "active:synthesis.md"


def test_load_unknown_name_raises(tmp_path):
    pm = _make_pm(tmp_path)
    with pytest.raises(KeyError):
        pm.load("Inexistant")


def test_save_writes_to_active_file(tmp_path):
    pm = _make_pm(tmp_path)
    pm.save("Synthèse slides", "new content")
    assert (tmp_path / "synthesis.md").read_text(encoding="utf-8") == "new content"


def test_reset_copies_default_and_returns_content(tmp_path):
    pm = _make_pm(tmp_path)
    result = pm.reset_to_default("Synthèse slides")
    assert result == "default:synthesis.md"
    assert (tmp_path / "synthesis.md").read_text(encoding="utf-8") == "default:synthesis.md"


def test_load_assistant_notes(tmp_path):
    pm = _make_pm(tmp_path)
    content = pm.load("Assistant notes")
    assert content == "active:notes_chat.md"
```

- [ ] **Step 2 : Lancer les tests — vérifier qu'ils échouent**

```
pytest tests/test_prompt_manager.py -v
```
Résultat attendu : `ImportError` sur `core.prompt_manager`.

- [ ] **Step 3 : Implémenter `core/prompt_manager.py`**

```python
# core/prompt_manager.py
from __future__ import annotations

from pathlib import Path

PROMPT_REGISTRY: dict[str, str] = {
    "Synthèse slides":         "synthesis.md",
    "Générateur de questions": "question_generator.md",
    "Assistant notes":         "notes_chat.md",
}

_DEFAULT_BASE = Path(__file__).parent.parent / "prompts"


class PromptManager:
    def __init__(self, base_dir: Path | None = None) -> None:
        self._base = Path(base_dir) if base_dir else _DEFAULT_BASE

    def list_prompts(self) -> list[str]:
        return list(PROMPT_REGISTRY.keys())

    def load(self, name: str) -> str:
        filename = PROMPT_REGISTRY[name]  # raises KeyError if unknown
        return (self._base / filename).read_text(encoding="utf-8")

    def save(self, name: str, content: str) -> None:
        filename = PROMPT_REGISTRY[name]
        path = self._base / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def reset_to_default(self, name: str) -> str:
        filename = PROMPT_REGISTRY[name]
        default = (self._base / "defaults" / filename).read_text(encoding="utf-8")
        (self._base / filename).write_text(default, encoding="utf-8")
        return default
```

- [ ] **Step 4 : Créer les fichiers prompts**

Créer `prompts/defaults/synthesis.md` :

```markdown
Synthesize the following course slide content into structured markdown.
Write a concise title (max 8 words), bullet points for key ideas, and
> **Definition:** blocks for important terms explicitly defined.
Output format:
## Slide {N} — [title]
- key idea 1
- key idea 2
> **Definition:** term — definition

Slide content:
{content}
```

Créer `prompts/defaults/question_generator.md` :

```markdown
Generate quiz questions from the following course content.
For each key concept, create one multiple-choice question with 4 options (A-D) and indicate the correct answer.
Format each question as YAML following the existing quiz template structure.

Course content:
{content}
```

Créer `prompts/defaults/notes_chat.md` :

```markdown
Tu es un assistant pédagogique. Aide l'utilisateur à comprendre, approfondir
et reformuler les contenus de cours. Réponds en français, de façon claire et concise.
```

Copier les 3 fichiers defaults vers `prompts/` (versions actives) :

```bash
cp prompts/defaults/synthesis.md prompts/synthesis.md
cp prompts/defaults/question_generator.md prompts/question_generator.md
cp prompts/defaults/notes_chat.md prompts/notes_chat.md
```

- [ ] **Step 5 : Lancer les tests — vérifier qu'ils passent**

```
pytest tests/test_prompt_manager.py -v
```
Résultat attendu : tous les tests PASS.

- [ ] **Step 6 : Commit**

```bash
git add core/prompt_manager.py prompts/ tests/test_prompt_manager.py
git commit -m "feat: add PromptManager with synthesis, question_generator, and notes_chat prompts"
```

---

## Task 3 : make_multi_turn_fn — `core/llm_client.py`

**Files:**
- Modify: `core/llm_client.py`
- Create: `tests/test_llm_client_multi_turn.py`

- [ ] **Step 1 : Écrire les tests en échec**

```python
# tests/test_llm_client_multi_turn.py
from unittest.mock import MagicMock, patch
import pytest
from core.llm_client import make_multi_turn_fn
from core.llm_config import LLMConfig


def _cfg_anthropic():
    return LLMConfig(provider="anthropic", model="claude-sonnet-4-6",
                     base_url="", temperature=0.7, max_tokens=1024)


def _cfg_openai():
    return LLMConfig(provider="openai", model="gpt-4o",
                     base_url="https://api.openai.com/v1",
                     temperature=0.7, max_tokens=1024)


def _mock_client(return_json):
    mock_resp = MagicMock()
    mock_resp.json.return_value = return_json
    mock_resp.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.post.return_value = mock_resp

    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=mock_client)
    ctx.__exit__ = MagicMock(return_value=False)
    return ctx, mock_client


def test_anthropic_multi_turn_returns_text():
    ctx, mock_client = _mock_client({"content": [{"text": "Réponse IA"}]})
    with patch("httpx.Client", return_value=ctx):
        fn = make_multi_turn_fn(_cfg_anthropic(), "sk-ant-test")
        result = fn([{"role": "user", "content": "Bonjour"}])
    assert result == "Réponse IA"


def test_anthropic_passes_full_history():
    ctx, mock_client = _mock_client({"content": [{"text": "ok"}]})
    messages = [
        {"role": "user", "content": "Question 1"},
        {"role": "assistant", "content": "Réponse 1"},
        {"role": "user", "content": "Question 2"},
    ]
    with patch("httpx.Client", return_value=ctx):
        fn = make_multi_turn_fn(_cfg_anthropic(), "sk-ant-test")
        fn(messages)
    call_payload = mock_client.post.call_args[1]["json"]
    assert call_payload["messages"] == messages


def test_openai_compatible_returns_text():
    ctx, mock_client = _mock_client(
        {"choices": [{"message": {"content": "OpenAI reply"}}]}
    )
    with patch("httpx.Client", return_value=ctx):
        fn = make_multi_turn_fn(_cfg_openai(), "sk-openai-test")
        result = fn([{"role": "user", "content": "Hello"}])
    assert result == "OpenAI reply"


def test_multi_turn_does_not_break_make_claude_fn():
    """make_claude_fn doit rester fonctionnel après l'ajout de make_multi_turn_fn."""
    from core.llm_client import make_claude_fn
    ctx, mock_client = _mock_client({"content": [{"text": "single turn"}]})
    with patch("httpx.Client", return_value=ctx):
        fn = make_claude_fn(_cfg_anthropic(), "sk-ant-test")
        result = fn("prompt simple")
    assert result == "single turn"
```

- [ ] **Step 2 : Lancer les tests — vérifier qu'ils échouent**

```
pytest tests/test_llm_client_multi_turn.py -v
```
Résultat attendu : `ImportError` sur `make_multi_turn_fn`.

- [ ] **Step 3 : Ajouter `make_multi_turn_fn` dans `core/llm_client.py`**

Ajouter à la fin du fichier, après `make_claude_fn` :

```python
def make_multi_turn_fn(
    config: LLMConfig, api_key: str
) -> Callable[[list[dict[str, str]]], str]:
    """Return a callable(messages) -> str for multi-turn conversations."""

    def multi_turn_fn(messages: list[dict[str, str]]) -> str:
        if config.provider == "anthropic":
            url = _ANTHROPIC_URL
            headers = {
                "x-api-key": api_key,
                "anthropic-version": _ANTHROPIC_VERSION,
                "content-type": "application/json",
            }
            payload = {
                "model": config.model,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature,
                "messages": messages,
            }
        else:
            base = config.base_url.rstrip("/")
            url = f"{base}/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "content-type": "application/json",
            }
            payload = {
                "model": config.model,
                "max_tokens": config.max_tokens,
                "temperature": config.temperature,
                "messages": messages,
            }

        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        if config.provider == "anthropic":
            return data["content"][0]["text"]
        return data["choices"][0]["message"]["content"]

    return multi_turn_fn
```

- [ ] **Step 4 : Lancer tous les tests LLM**

```
pytest tests/test_llm_client_multi_turn.py tests/test_llm_config.py -v
```
Résultat attendu : tous PASS.

- [ ] **Step 5 : Commit**

```bash
git add core/llm_client.py tests/test_llm_client_multi_turn.py
git commit -m "feat: add make_multi_turn_fn for multi-turn LLM conversations"
```

---

## Task 4 : Note widgets — `ui/note_widgets.py`

**Files:**
- Create: `ui/note_widgets.py`
- Modify: `requirements.txt` (Pillow)

- [ ] **Step 1 : Ajouter Pillow dans `requirements.txt`**

```
customtkinter>=5.2.0
pymupdf>=1.24.0
httpx>=0.27.0
keyring>=24.0.0
Pillow>=10.0.0
pytest>=8.0.0
```

Puis installer : `pip install Pillow>=10.0.0`

- [ ] **Step 2 : Écrire un test d'import (smoke test)**

```python
# tests/test_note_widgets_smoke.py
def test_note_widgets_module_exports():
    import ui.note_widgets as m
    assert hasattr(m, "SlideWidget")
    assert hasattr(m, "CalloutWidget")
    assert hasattr(m, "TableWidget")
    assert hasattr(m, "CodeWidget")
    assert hasattr(m, "ImageWidget")
    assert hasattr(m, "ParagraphWidget")
    assert hasattr(m, "WIDGET_MAP")
```

- [ ] **Step 3 : Lancer le test — vérifier qu'il échoue**

```
pytest tests/test_note_widgets_smoke.py -v
```
Résultat attendu : `ImportError`.

- [ ] **Step 4 : Créer `ui/note_widgets.py`**

```python
# ui/note_widgets.py
from __future__ import annotations

import re
import threading
from pathlib import Path
from typing import Callable, TYPE_CHECKING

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
    "note":       {"border": "#4a9eff", "bg": "#1a2a3a", "icon": "ℹ"},
    "tip":        {"border": "#3dba6f", "bg": "#1a2a1a", "icon": "💡"},
    "warning":    {"border": "#f0b429", "bg": "#2a2010", "icon": "⚠"},
    "definition": {"border": "#9b59b6", "bg": "#1e1a2a", "icon": "📖"},
    "important":  {"border": "#e05d5d", "bg": "#2a1a1a", "icon": "❗"},
}
_DEFAULT_CALLOUT_STYLE = {"border": "#5a6680", "bg": "#1a1f2e", "icon": "•"}


class _BaseWidget(ctk.CTkFrame):
    """Shared contract for all note widgets."""

    def __init__(self, parent, block: Block, on_edit_start: Callable | None, **kwargs):
        super().__init__(parent, **kwargs)
        self._block = block
        self._on_edit_start = on_edit_start
        self._edit_box: ctk.CTkTextbox | None = None
        self._render_frame: ctk.CTkFrame | None = None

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

    def _build(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x")

        # Header row: badge + title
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

        # Separator
        ctk.CTkFrame(frame, height=1, fg_color="#2a3a5a").pack(fill="x", padx=6)

        # Content area — lazy: rendered inline by NoteRenderer
        content_area = ctk.CTkFrame(frame, fg_color="transparent")
        content_area.pack(fill="x", padx=8, pady=(4, 6))

        # Render inner content blocks
        from core.md_block_parser import BlockParser
        from ui.md_renderer import render as md_render
        inner_text = self._block.raw_markdown.split("\n", 1)[1] if "\n" in self._block.raw_markdown else ""
        inner_blocks = BlockParser().parse_content(inner_text)
        md_render(inner_blocks, content_area, on_edit_start=None)

        # Click on header → edit mode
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
```

- [ ] **Step 5 : Lancer le test smoke**

```
pytest tests/test_note_widgets_smoke.py -v
```
Résultat attendu : PASS.

- [ ] **Step 6 : Commit**

```bash
git add ui/note_widgets.py tests/test_note_widgets_smoke.py requirements.txt
git commit -m "feat: add note widgets (SlideWidget, CalloutWidget, TableWidget, CodeWidget, ImageWidget, ParagraphWidget)"
```

---

## Task 5 : NoteRenderer — `ui/md_renderer.py`

**Files:**
- Create: `ui/md_renderer.py`

- [ ] **Step 1 : Écrire le test smoke**

```python
# tests/test_md_renderer_smoke.py
def test_md_renderer_exports():
    from ui.md_renderer import render
    assert callable(render)
```

- [ ] **Step 2 : Lancer le test — vérifier qu'il échoue**

```
pytest tests/test_md_renderer_smoke.py -v
```
Résultat attendu : `ImportError`.

- [ ] **Step 3 : Créer `ui/md_renderer.py`**

```python
# ui/md_renderer.py
from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from core.md_block_parser import Block
from ui.note_widgets import WIDGET_MAP, _BaseWidget


def render(
    blocks: list[Block],
    container: ctk.CTkFrame,
    on_edit_start: Callable | None = None,
) -> list[_BaseWidget]:
    """Instantiate one widget per block and pack into container."""
    widgets: list[_BaseWidget] = []
    for block in blocks:
        widget_cls = WIDGET_MAP.get(type(block))
        if widget_cls is None:
            continue
        widget = widget_cls(container, block=block, on_edit_start=on_edit_start)
        widget.pack(fill="x", padx=4, pady=2)
        widgets.append(widget)
    return widgets
```

- [ ] **Step 4 : Lancer le test**

```
pytest tests/test_md_renderer_smoke.py -v
```
Résultat attendu : PASS.

- [ ] **Step 5 : Commit**

```bash
git add ui/md_renderer.py tests/test_md_renderer_smoke.py
git commit -m "feat: add NoteRenderer dispatcher"
```

---

## Task 6 : Search overlay — `ui/note_search.py`

**Files:**
- Create: `ui/note_search.py`

- [ ] **Step 1 : Écrire le test smoke**

```python
# tests/test_note_search_smoke.py
def test_note_search_exports():
    from ui.note_search import NoteSearch
    assert NoteSearch is not None
```

- [ ] **Step 2 : Lancer le test — vérifier qu'il échoue**

```
pytest tests/test_note_search_smoke.py -v
```

- [ ] **Step 3 : Créer `ui/note_search.py`**

```python
# ui/note_search.py
from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from ui.theme import BG_SIDEBAR, BG_CARD, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, ACCENT, ACCENT_HOVER, FONT_SMALL, FONT_TINY


class NoteSearch(ctk.CTkFrame):
    """Ctrl+F search overlay. Place() it on top of NoteView's content area."""

    def __init__(
        self,
        parent,
        on_navigate: Callable[[int], None],   # called with widget index to scroll to
        on_close: Callable[[], None],
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_SIDEBAR)
        kwargs.setdefault("corner_radius", 6)
        super().__init__(parent, **kwargs)
        self._on_navigate = on_navigate
        self._on_close = on_close
        self._matches: list[int] = []   # widget indices with matches
        self._current = 0
        self._build()

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.columnconfigure(1, weight=1)

        self._entry = ctk.CTkEntry(
            self, placeholder_text="Rechercher…",
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
            width=200,
        )
        self._entry.grid(row=0, column=0, padx=(8, 4), pady=6, sticky="ew")
        self._entry.bind("<Return>", lambda _e: self._step(1))
        self._entry.bind("<KeyRelease>", lambda _e: self._search())

        self._counter = ctk.CTkLabel(
            self, text="", text_color=TEXT_DIM, font=FONT_TINY, width=50,
        )
        self._counter.grid(row=0, column=1, padx=4)

        ctk.CTkButton(
            self, text="↑", width=28, font=FONT_SMALL,
            fg_color="transparent", hover_color="#2d3448",
            command=lambda: self._step(-1),
        ).grid(row=0, column=2, padx=2)

        ctk.CTkButton(
            self, text="↓", width=28, font=FONT_SMALL,
            fg_color="transparent", hover_color="#2d3448",
            command=lambda: self._step(1),
        ).grid(row=0, column=3, padx=2)

        ctk.CTkButton(
            self, text="✕", width=28, font=FONT_SMALL,
            fg_color="transparent", hover_color="#2d3448",
            command=self._close,
        ).grid(row=0, column=4, padx=(2, 8))

    # ── Search logic ──────────────────────────────────────────────────────────

    def open(self, widgets: list) -> None:
        self._widgets = widgets
        self.lift()
        self._entry.focus_set()

    def _search(self) -> None:
        query = self._entry.get().strip().lower()
        self._matches = []
        if not query or not hasattr(self, "_widgets"):
            self._counter.configure(text="")
            return
        for idx, w in enumerate(self._widgets):
            block = getattr(w, "_block", None)
            if block and query in getattr(block, "raw_markdown", "").lower():
                self._matches.append(idx)
        total = len(self._matches)
        if total == 0:
            self._counter.configure(text="0 / 0")
            return
        self._current = 0
        self._counter.configure(text=f"1 / {total}")
        self._on_navigate(self._matches[0])

    def _step(self, direction: int) -> None:
        if not self._matches:
            return
        self._current = (self._current + direction) % len(self._matches)
        self._counter.configure(text=f"{self._current + 1} / {len(self._matches)}")
        self._on_navigate(self._matches[self._current])

    def _close(self) -> None:
        self._on_close()
```

- [ ] **Step 4 : Lancer le test smoke**

```
pytest tests/test_note_search_smoke.py -v
```
Résultat attendu : PASS.

- [ ] **Step 5 : Commit**

```bash
git add ui/note_search.py tests/test_note_search_smoke.py
git commit -m "feat: add NoteSearch Ctrl+F overlay"
```

---

## Task 7 : NotesView (base) — `ui/notes_view.py`

Crée la vue Notes complète : sélecteur de fichier, TOC sidebar, breadcrumb, raccourcis clavier, Live Preview. Le chat modal sera ajouté en Task 9.

**Files:**
- Create: `ui/notes_view.py`

- [ ] **Step 1 : Écrire le test smoke**

```python
# tests/test_notes_view_smoke.py
def test_notes_view_exports():
    from ui.notes_view import NotesView
    assert NotesView is not None
```

- [ ] **Step 2 : Lancer le test — vérifier qu'il échoue**

```
pytest tests/test_notes_view_smoke.py -v
```

- [ ] **Step 3 : Créer `ui/notes_view.py` (partie base)**

```python
# ui/notes_view.py
from __future__ import annotations

import threading
from datetime import date
from pathlib import Path
from typing import Callable

import customtkinter as ctk

from core.md_block_parser import BlockParser, SlideBlock
from ui.md_renderer import render as md_render
from ui.note_search import NoteSearch
from ui.note_widgets import _BaseWidget
from ui.theme import (
    BG_APP, BG_HEADER, BG_CARD, BG_SIDEBAR,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_EXPLAIN,
    ACCENT, ACCENT_HOVER, SIDEBAR_HOVER,
    FONT_TITLE, FONT_BUTTON, FONT_SMALL, FONT_TINY,
)


class NotesView(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        get_claude_fn: Callable[[], Callable[[str], str]],
        get_all_md_paths: Callable[[], list[Path]],
        get_multi_turn_fn: Callable[[], Callable[[list[dict]], str] | None],
        get_system_prompt: Callable[[], str],
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_APP)
        super().__init__(parent, **kwargs)

        self._get_claude_fn = get_claude_fn
        self._get_all_md_paths = get_all_md_paths
        self._get_multi_turn_fn = get_multi_turn_fn
        self._get_system_prompt = get_system_prompt

        self._course_path: Path | None = None
        self._current_file: Path | None = None
        self._parser = BlockParser()
        self._slide_blocks: list[SlideBlock] = []
        self._widgets: list[_BaseWidget] = []
        self._active_widget: _BaseWidget | None = None
        self._nav_history: list[int] = []   # scroll positions visited
        self._search_open = False

        self._build()

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Header ────────────────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            header, text="   Notes",
            font=FONT_TITLE, text_color=TEXT_PRIMARY, anchor="w",
        ).pack(side="left", padx=12, pady=10)

        # File selector
        self._file_var = ctk.StringVar(value="— Aucun fichier —")
        self._file_menu = ctk.CTkOptionMenu(
            header,
            variable=self._file_var,
            values=["— Aucun fichier —"],
            font=FONT_SMALL,
            fg_color=BG_APP,
            button_color=ACCENT,
            button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=BG_CARD,
            text_color=TEXT_PRIMARY,
            width=280,
            command=self._on_file_selected,
        )
        self._file_menu.pack(side="left", padx=8, pady=8)

        # Breadcrumb
        self._breadcrumb = ctk.CTkLabel(
            header, text="", text_color=TEXT_DIM, font=FONT_TINY, anchor="w",
        )
        self._breadcrumb.pack(side="left", padx=8, fill="x", expand=True)

        # ── Body (TOC + Content) ──────────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # TOC sidebar
        toc_frame = ctk.CTkFrame(body, fg_color=BG_SIDEBAR, width=200, corner_radius=0)
        toc_frame.grid(row=0, column=0, sticky="nsw")
        toc_frame.pack_propagate(False)

        ctk.CTkLabel(
            toc_frame, text="SLIDES",
            text_color=TEXT_DIM, font=FONT_TINY, anchor="w",
        ).pack(fill="x", padx=10, pady=(10, 4))

        self._toc_scroll = ctk.CTkScrollableFrame(toc_frame, fg_color="transparent")
        self._toc_scroll.pack(fill="both", expand=True, padx=4)

        # Content area
        content_wrapper = ctk.CTkFrame(body, fg_color="transparent")
        content_wrapper.grid(row=0, column=1, sticky="nsew")
        content_wrapper.grid_rowconfigure(0, weight=1)
        content_wrapper.grid_columnconfigure(0, weight=1)

        self._content_scroll = ctk.CTkScrollableFrame(
            content_wrapper, fg_color=BG_APP, corner_radius=0,
        )
        self._content_scroll.grid(row=0, column=0, sticky="nsew")

        # Search overlay (hidden initially)
        self._search_bar = NoteSearch(
            content_wrapper,
            on_navigate=self._scroll_to_widget_idx,
            on_close=self._close_search,
        )

        # ── Keyboard bindings ─────────────────────────────────────────────────
        self.bind_all("<Control-f>", lambda _e: self._open_search())
        self.bind_all("<Control-F>", lambda _e: self._open_search())
        self.bind_all("<Control-s>", lambda _e: self._save_active_widget())
        self.bind_all("<Control-S>", lambda _e: self._save_active_widget())
        self.bind_all("<Up>", lambda _e: self._navigate_slide(-1))
        self.bind_all("<Down>", lambda _e: self._navigate_slide(1))
        self.bind_all("<Alt-Left>", lambda _e: self._nav_back())

    # ── Public API ────────────────────────────────────────────────────────────

    def set_course(self, course_path: str | None) -> None:
        """Called by AppWindow when the user switches to Notes mode."""
        self._course_path = Path(course_path) if course_path else None
        self._refresh_file_list()

    # ── File list ─────────────────────────────────────────────────────────────

    def _refresh_file_list(self) -> None:
        if not self._course_path:
            self._file_menu.configure(values=["— Aucun cours connecté —"])
            self._file_var.set("— Aucun cours connecté —")
            return
        cours_dir = self._course_path / "03_COURS"
        if not cours_dir.exists():
            self._file_menu.configure(values=["— Dossier 03_COURS introuvable —"])
            self._file_var.set("— Dossier 03_COURS introuvable —")
            return
        md_files = sorted(cours_dir.glob("*.md"))
        if not md_files:
            self._file_menu.configure(values=["— Aucun fichier .md —"])
            self._file_var.set("— Aucun fichier .md —")
            return
        names = [f.name for f in md_files]
        self._file_menu.configure(values=names)
        self._file_var.set(names[0])
        self._on_file_selected(names[0])

    def _on_file_selected(self, name: str) -> None:
        if not self._course_path or name.startswith("—"):
            return
        path = self._course_path / "03_COURS" / name
        if path.exists():
            self._load_file(path)

    # ── File loading + rendering ──────────────────────────────────────────────

    def _load_file(self, path: Path) -> None:
        self._exit_active_widget()
        self._current_file = path
        self._current_slide_idx = 0

        # Clear content
        for widget in self._content_scroll.winfo_children():
            widget.destroy()
        for widget in self._toc_scroll.winfo_children():
            widget.destroy()
        self._widgets = []
        self._slide_blocks = []

        text = path.read_text(encoding="utf-8")
        self._slide_blocks = self._parser.parse(text)

        if not self._slide_blocks:
            ctk.CTkLabel(
                self._content_scroll,
                text="Aucune slide trouvée dans ce fichier.",
                text_color=TEXT_DIM, font=FONT_SMALL,
            ).pack(padx=16, pady=16)
            return

        # Build TOC
        for slide in self._slide_blocks:
            self._add_toc_entry(slide)

        # Render widgets
        for slide in self._slide_blocks:
            slide_widget = self._make_slide_widget(slide)
            self._widgets.append(slide_widget)

        # Breadcrumb
        self._update_breadcrumb(0)

    def _make_slide_widget(self, slide: SlideBlock) -> _BaseWidget:
        from ui.note_widgets import SlideWidget
        w = SlideWidget(
            self._content_scroll,
            block=slide,
            on_edit_start=self._on_edit_start,
        )
        w.pack(fill="x", padx=8, pady=4)

        # + note button
        btn = ctk.CTkButton(
            self._content_scroll,
            text="+ note",
            width=70, height=22,
            font=FONT_TINY,
            fg_color="transparent",
            border_width=1, border_color="#2a3347",
            hover_color=SIDEBAR_HOVER,
            text_color=TEXT_DIM,
            command=lambda s=slide: self._open_chat_modal(s),
        )
        btn.pack(anchor="e", padx=12, pady=(0, 8))
        return w

    # ── TOC ───────────────────────────────────────────────────────────────────

    def _add_toc_entry(self, slide: SlideBlock) -> None:
        btn = ctk.CTkButton(
            self._toc_scroll,
            text=f"{slide.number}  {slide.title[:22]}",
            anchor="w",
            fg_color="transparent", hover_color=SIDEBAR_HOVER,
            text_color=TEXT_SECONDARY, font=FONT_TINY,
            command=lambda idx=slide.number - 1: self._scroll_to_widget_idx(idx),
        )
        btn.pack(fill="x", pady=1)

    # ── Navigation ────────────────────────────────────────────────────────────

    def _scroll_to_widget_idx(self, idx: int) -> None:
        if 0 <= idx < len(self._widgets):
            self._nav_history.append(idx)
            self._content_scroll._parent_canvas.yview_moveto(
                idx / max(len(self._widgets), 1)
            )
            self._update_breadcrumb(idx)

    def _navigate_slide(self, direction: int) -> None:
        if not self._slide_blocks:
            return
        new_idx = max(0, min(len(self._slide_blocks) - 1,
                             getattr(self, "_current_slide_idx", 0) + direction))
        self._current_slide_idx = new_idx
        self._scroll_to_widget_idx(new_idx)

    def _nav_back(self) -> None:
        if len(self._nav_history) > 1:
            self._nav_history.pop()
            self._scroll_to_widget_idx(self._nav_history[-1])

    def _update_breadcrumb(self, idx: int) -> None:
        if not self._slide_blocks or idx >= len(self._slide_blocks):
            return
        slide = self._slide_blocks[idx]
        fname = self._current_file.stem if self._current_file else ""
        self._breadcrumb.configure(
            text=f"{fname}  ›  Slide {slide.number} — {slide.title}"
        )

    # ── Live Preview ──────────────────────────────────────────────────────────

    def _on_edit_start(self, widget: _BaseWidget) -> None:
        if self._active_widget and self._active_widget is not widget:
            self._exit_active_widget()
        self._active_widget = widget

    def _exit_active_widget(self) -> None:
        if self._active_widget:
            new_raw = self._active_widget.exit_edit_mode()
            self._save_raw_to_file(new_raw, self._active_widget._block.raw_markdown)
            self._active_widget = None

    def _save_active_widget(self) -> None:
        self._exit_active_widget()

    def _save_raw_to_file(self, new_raw: str, old_raw: str) -> None:
        if not self._current_file or new_raw == old_raw:
            return
        text = self._current_file.read_text(encoding="utf-8")
        updated = text.replace(old_raw, new_raw, 1)
        self._current_file.write_text(updated, encoding="utf-8")

    # ── Search ────────────────────────────────────────────────────────────────

    def _open_search(self) -> None:
        if not self._search_open:
            self._search_open = True
            self._search_bar.place(relx=0, rely=0, relwidth=1)
            self._search_bar.open(self._widgets)

    def _close_search(self) -> None:
        self._search_open = False
        self._search_bar.place_forget()

    # ── Chat modal (implémenté en Task 9) ────────────────────────────────────

    def _open_chat_modal(self, section: SlideBlock) -> None:
        pass  # sera complété en Task 9
```

- [ ] **Step 4 : Lancer le test smoke**

```
pytest tests/test_notes_view_smoke.py -v
```
Résultat attendu : PASS.

- [ ] **Step 5 : Commit**

```bash
git add ui/notes_view.py tests/test_notes_view_smoke.py
git commit -m "feat: add NotesView base (TOC, breadcrumb, Live Preview, keyboard shortcuts)"
```

---

## Task 8 : LLMSettingsModal — onglet Prompts

Remplace le scroll vertical par un `CTkTabview` à deux onglets : **Config** (contenu actuel) et **Prompts**.

**Files:**
- Modify: `ui/llm_settings_modal.py`

- [ ] **Step 1 : Réécrire `ui/llm_settings_modal.py`**

Remplacer la méthode `_build` et le constructeur par la version avec `CTkTabview`. Modifier la géométrie de `440x600` → `600x680`. Les autres méthodes (`_load`, `_save_key`, etc.) restent **identiques**.

Remplacer uniquement les parties suivantes dans `llm_settings_modal.py` :

Changer la géométrie dans `__init__` :
```python
# Avant :
self.geometry("440x600")
# Après :
self.geometry("600x680")
```

Ajouter `self._prompt_manager` dans `__init__`, avant `self._build()` :
```python
from core.prompt_manager import PromptManager
self._prompt_mgr = PromptManager()
self._current_prompt_name: str = ""
```

Remplacer entièrement la méthode `_build` :
```python
def _build(self):
    ctk.CTkLabel(
        self, text="Paramètres LLM",
        text_color=TEXT_PRIMARY, font=FONT_SIDEBAR, anchor="w",
    ).pack(fill="x", padx=16, pady=(14, 6))

    ctk.CTkFrame(self, height=1, fg_color="#2a3347").pack(fill="x")

    tabs = ctk.CTkTabview(self, fg_color=BG_SIDEBAR, segmented_button_fg_color="#1a1f2e")
    tabs.pack(fill="both", expand=True, padx=8, pady=8)

    cfg_tab = tabs.add("Config")
    self._build_config_tab(cfg_tab)

    prompt_tab = tabs.add("Prompts")
    self._build_prompts_tab(prompt_tab)
```

Ajouter la méthode `_build_config_tab` (déplace le contenu actuel de `_build`) :
```python
def _build_config_tab(self, parent):
    inner = ctk.CTkFrame(parent, fg_color="transparent")
    inner.pack(fill="x", padx=8, pady=4)

    # ── Provider ──────────────────────────────────────────────────────────
    self._section(inner, "Fournisseur")
    self._provider_btn = ctk.CTkSegmentedButton(
        inner, values=["Anthropic", "OpenAI-compatible"],
        command=self._on_provider_change, font=FONT_SMALL,
    )
    self._provider_btn.set("Anthropic")
    self._provider_btn.pack(fill="x", pady=(2, 8))

    # ── API Key ───────────────────────────────────────────────────────────
    self._section(inner, "Clé API")
    key_row = ctk.CTkFrame(inner, fg_color="transparent")
    key_row.pack(fill="x", pady=(2, 0))
    key_row.columnconfigure(0, weight=1)

    self._key_entry = ctk.CTkEntry(
        key_row, show="•", placeholder_text="Aucune clé enregistrée",
        font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
    )
    self._key_entry.grid(row=0, column=0, sticky="ew", padx=(0, 4))

    self._eye_btn = ctk.CTkButton(
        key_row, text="👁", width=32, fg_color="transparent",
        hover_color="#2d3448", font=FONT_SMALL,
        command=self._toggle_key_visibility,
    )
    self._eye_btn.grid(row=0, column=1)

    self._save_key_btn = ctk.CTkButton(
        inner, text="Enregistrer la clé",
        fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_SMALL,
        command=self._save_key,
    )
    self._save_key_btn.pack(fill="x", pady=(4, 0))

    self._key_status = ctk.CTkLabel(
        inner, text="", text_color=TEXT_DIM, font=FONT_TINY, anchor="w",
    )
    self._key_status.pack(fill="x", pady=(2, 6))

    # ── Model ─────────────────────────────────────────────────────────────
    self._section(inner, "Modèle")
    self._model_entry = ctk.CTkEntry(
        inner, placeholder_text="claude-sonnet-4-6",
        font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
    )
    self._model_entry.pack(fill="x", pady=(2, 8))

    # ── Base URL (OpenAI only) ────────────────────────────────────────────
    self._base_url_label = ctk.CTkLabel(
        inner, text="BASE URL", text_color=TEXT_DIM,
        font=FONT_TINY, anchor="w",
    )
    self._base_url_entry = ctk.CTkEntry(
        inner, placeholder_text="https://api.openai.com/v1",
        font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
    )

    # ── Defaults ─────────────────────────────────────────────────────────
    ctk.CTkFrame(inner, height=1, fg_color="#2a3347").pack(fill="x", pady=(4, 4))
    self._section(inner, "Paramètres par défaut")

    temp_row = ctk.CTkFrame(inner, fg_color="transparent")
    temp_row.pack(fill="x", pady=(2, 0))
    ctk.CTkLabel(temp_row, text="Température",
                 text_color=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left")
    self._temp_val = ctk.CTkLabel(temp_row, text="0.7",
                                  text_color=TEXT_PRIMARY, font=FONT_SMALL, width=30)
    self._temp_val.pack(side="right")
    self._temp_slider = ctk.CTkSlider(
        inner, from_=0.0, to=1.0, number_of_steps=10,
        command=self._on_temp_change,
    )
    self._temp_slider.set(0.7)
    self._temp_slider.pack(fill="x", pady=(2, 6))

    tok_row = ctk.CTkFrame(inner, fg_color="transparent")
    tok_row.pack(fill="x", pady=(0, 2))
    ctk.CTkLabel(tok_row, text="Max tokens",
                 text_color=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left")
    self._tokens_entry = ctk.CTkEntry(
        inner, placeholder_text="1024", width=80,
        font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
    )
    self._tokens_entry.pack(anchor="w", pady=(0, 4))

    ctk.CTkButton(
        inner, text="Sauvegarder",
        fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_BUTTON,
        command=self._save_config,
    ).pack(fill="x", pady=(4, 0))

    # ── Test panel ────────────────────────────────────────────────────────
    ctk.CTkFrame(inner, height=1, fg_color="#2a3347").pack(fill="x", pady=(8, 0))
    test_frame = ctk.CTkFrame(inner, fg_color="transparent")
    test_frame.pack(fill="x", pady=8)

    self._test_btn = ctk.CTkButton(
        test_frame, text="Tester la connexion",
        fg_color="#1e3a5f", hover_color="#1a3255", font=FONT_BUTTON,
        command=self._run_tests,
    )
    self._test_btn.pack(fill="x", pady=(0, 8))

    self._check_rows: list[tuple[ctk.CTkLabel, ctk.CTkLabel]] = []
    for name in CHECK_NAMES:
        row = ctk.CTkFrame(test_frame, fg_color="transparent")
        row.pack(fill="x", pady=1)
        icon_lbl = ctk.CTkLabel(row, text=_CHECK_ICON_IDLE,
                                text_color=_COLOR_IDLE, font=FONT_SMALL, width=24, anchor="w")
        icon_lbl.pack(side="left")
        name_lbl = ctk.CTkLabel(row, text=name,
                                text_color=TEXT_DIM, font=FONT_SMALL, anchor="w")
        name_lbl.pack(side="left", fill="x", expand=True)
        self._check_rows.append((icon_lbl, name_lbl))

    self._error_label = ctk.CTkLabel(
        test_frame, text="", text_color=_COLOR_FAIL,
        font=FONT_TINY, anchor="w", wraplength=540,
    )
    self._error_label.pack(fill="x", pady=(4, 0))
```

Ajouter la méthode `_build_prompts_tab` :
```python
def _build_prompts_tab(self, parent):
    top = ctk.CTkFrame(parent, fg_color="transparent")
    top.pack(fill="x", padx=8, pady=(8, 4))
    top.columnconfigure(0, weight=1)

    names = self._prompt_mgr.list_prompts()
    self._current_prompt_name = names[0] if names else ""

    self._prompt_dropdown = ctk.CTkOptionMenu(
        top, values=names, font=FONT_SMALL,
        fg_color="#111827", button_color=ACCENT, button_hover_color=ACCENT_HOVER,
        dropdown_fg_color=BG_SIDEBAR, text_color=TEXT_PRIMARY,
        command=self._on_prompt_selected,
    )
    self._prompt_dropdown.set(self._current_prompt_name)
    self._prompt_dropdown.grid(row=0, column=0, sticky="ew", padx=(0, 4))

    import os, subprocess, sys
    def open_folder():
        folder = str(self._prompt_mgr._base)
        if sys.platform == "win32":
            os.startfile(folder)
        else:
            subprocess.Popen(["xdg-open", folder])

    ctk.CTkButton(
        top, text="📁", width=32, fg_color="transparent",
        hover_color=SIDEBAR_HOVER, font=FONT_SMALL, command=open_folder,
    ).grid(row=0, column=1)

    ctk.CTkFrame(parent, height=1, fg_color="#2a3347").pack(fill="x", padx=8)

    self._prompt_editor = ctk.CTkTextbox(
        parent, font=("Courier New", 11),
        fg_color="#111827", border_color="#2a3347",
        wrap="word",
    )
    self._prompt_editor.pack(fill="both", expand=True, padx=8, pady=8)

    btn_row = ctk.CTkFrame(parent, fg_color="transparent")
    btn_row.pack(fill="x", padx=8, pady=(0, 8))
    btn_row.columnconfigure(0, weight=1)
    btn_row.columnconfigure(1, weight=1)

    ctk.CTkButton(
        btn_row, text="Rétablir défaut",
        fg_color="transparent", border_width=1, border_color="#2a3347",
        hover_color=SIDEBAR_HOVER, font=FONT_SMALL,
        command=self._reset_prompt,
    ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

    ctk.CTkButton(
        btn_row, text="Sauvegarder",
        fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_SMALL,
        command=self._save_prompt,
    ).grid(row=0, column=1, sticky="ew")

    # Load initial prompt
    self._on_prompt_selected(self._current_prompt_name)

def _on_prompt_selected(self, name: str) -> None:
    self._current_prompt_name = name
    try:
        content = self._prompt_mgr.load(name)
    except Exception:
        content = ""
    self._prompt_editor.delete("1.0", "end")
    self._prompt_editor.insert("1.0", content)

def _save_prompt(self) -> None:
    content = self._prompt_editor.get("1.0", "end-1c")
    self._prompt_mgr.save(self._current_prompt_name, content)

def _reset_prompt(self) -> None:
    content = self._prompt_mgr.reset_to_default(self._current_prompt_name)
    self._prompt_editor.delete("1.0", "end")
    self._prompt_editor.insert("1.0", content)
```

- [ ] **Step 2 : Lancer le test d'import général**

```
pytest tests/ -v --ignore=tests/test_note_widgets_smoke.py
```
Résultat attendu : tous les tests précédents restent PASS.

- [ ] **Step 3 : Vérification manuelle**

```bash
python main.py
```
- Ouvrir ⚙ → vérifier que la modale affiche deux onglets : **Config** et **Prompts**
- Onglet Config : mêmes contrôles qu'avant, test de connexion fonctionnel
- Onglet Prompts : dropdown avec 3 entrées, zone texte éditable, boutons Sauvegarder / Rétablir défaut

- [ ] **Step 4 : Commit**

```bash
git add ui/llm_settings_modal.py
git commit -m "feat: add Prompts tab to LLMSettingsModal with PromptManager integration"
```

---

## Task 9 : Chat modal — compléter `ui/notes_view.py`

Remplace le `pass` de `_open_chat_modal` par l'implémentation complète du chat multi-tour.

**Files:**
- Modify: `ui/notes_view.py`

- [ ] **Step 1 : Remplacer `_open_chat_modal` dans `ui/notes_view.py`**

Supprimer :
```python
def _open_chat_modal(self, section: SlideBlock) -> None:
    pass  # sera complété en Task 9
```

Remplacer par :
```python
def _open_chat_modal(self, section: SlideBlock) -> None:
    multi_turn_fn = self._get_multi_turn_fn()
    modal = ctk.CTkToplevel(self)
    modal.title(f"Slide {section.number} — {section.title}")
    modal.geometry("520x620")
    modal.resizable(True, True)
    modal.configure(fg_color=BG_APP)
    modal.grab_set()

    # ── State ─────────────────────────────────────────────────────────────
    history: list[dict[str, str]] = []
    last_ai_message: list[str] = [""]   # mutable container for closure

    # ── Layout ────────────────────────────────────────────────────────────
    ctk.CTkLabel(
        modal,
        text=f"Slide {section.number} — {section.title}",
        text_color=TEXT_EXPLAIN, font=FONT_TITLE, anchor="w",
    ).pack(fill="x", padx=12, pady=(10, 4))

    ctk.CTkFrame(modal, height=1, fg_color="#2a3347").pack(fill="x")

    # Slide preview
    preview = ctk.CTkTextbox(
        modal, height=80, font=FONT_SMALL,
        fg_color=BG_CARD, text_color=TEXT_DIM,
        state="normal", wrap="word",
    )
    preview.insert("1.0", section.raw_markdown)
    preview.configure(state="disabled")
    preview.pack(fill="x", padx=10, pady=6)

    ctk.CTkFrame(modal, height=1, fg_color="#2a3347").pack(fill="x")

    # Chat scroll area
    chat_frame = ctk.CTkScrollableFrame(modal, fg_color="transparent")
    chat_frame.pack(fill="both", expand=True, padx=8, pady=4)

    # Input row
    input_row = ctk.CTkFrame(modal, fg_color="transparent")
    input_row.pack(fill="x", padx=10, pady=(2, 4))
    input_row.columnconfigure(0, weight=1)

    entry = ctk.CTkEntry(
        input_row, placeholder_text="Saisir un message…",
        font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
    )
    entry.grid(row=0, column=0, sticky="ew", padx=(0, 4))

    send_btn = ctk.CTkButton(
        input_row, text="Envoyer", width=80,
        fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_SMALL,
    )
    send_btn.grid(row=0, column=1)

    save_btn = ctk.CTkButton(
        modal, text="Enregistrer comme note",
        fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_BUTTON,
    )
    save_btn.pack(fill="x", padx=10, pady=(0, 10))

    # ── Helpers ───────────────────────────────────────────────────────────

    def add_bubble(role: str, text: str) -> None:
        is_ai = role == "assistant"
        bubble = ctk.CTkLabel(
            chat_frame,
            text=text,
            text_color=TEXT_PRIMARY if is_ai else TEXT_SECONDARY,
            fg_color=BG_CARD if is_ai else ACCENT,
            font=FONT_SMALL,
            anchor="w",
            justify="left",
            wraplength=380,
            corner_radius=6,
        )
        bubble.pack(
            fill="x" if is_ai else None,
            anchor="w" if is_ai else "e",
            padx=8, pady=3,
        )
        chat_frame._parent_canvas.yview_moveto(1.0)

    def send(_event=None) -> None:
        text = entry.get().strip()
        if not text:
            return
        entry.delete(0, "end")
        send_btn.configure(state="disabled")

        add_bubble("user", text)
        history.append({"role": "user", "content": text})

        # Loading indicator
        loading = ctk.CTkLabel(
            chat_frame, text="…",
            text_color=TEXT_DIM, font=FONT_SMALL, anchor="w",
        )
        loading.pack(fill="x", padx=8, pady=2)
        chat_frame._parent_canvas.yview_moveto(1.0)

        if multi_turn_fn is None:
            loading.destroy()
            add_bubble("assistant", "⚠ Aucune clé API configurée. Ouvrez ⚙ pour configurer le LLM.")
            send_btn.configure(state="normal")
            return

        def run():
            try:
                reply = multi_turn_fn(history)
            except Exception as exc:
                reply = f"⚠ Erreur : {exc}"
            modal.after(0, lambda: _on_reply(reply, loading))

        threading.Thread(target=run, daemon=True).start()

    def _on_reply(reply: str, loading_lbl: ctk.CTkLabel) -> None:
        loading_lbl.destroy()
        history.append({"role": "assistant", "content": reply})
        last_ai_message[0] = reply
        add_bubble("assistant", reply)
        send_btn.configure(state="normal")

    def save_as_note() -> None:
        note_text = last_ai_message[0]
        if not note_text or not self._current_file:
            return
        self._append_note_to_file(self._current_file, section.number, note_text)
        modal.destroy()
        self._load_file(self._current_file)

    send_btn.configure(command=send)
    entry.bind("<Return>", send)
    save_btn.configure(command=save_as_note)

    # ── Init chat ─────────────────────────────────────────────────────────

    def init_chat() -> None:
        system_prompt = self._get_system_prompt() or (
            "Tu es un assistant pédagogique. Aide l'utilisateur à comprendre, "
            "approfondir et reformuler les contenus de cours. "
            "Réponds en français, de façon claire et concise."
        )
        # Build context from all .md files
        md_paths = self._get_all_md_paths()
        context_parts = []
        for p in md_paths:
            try:
                context_parts.append(f"--- {p.name} ---\n{p.read_text(encoding='utf-8')}")
            except Exception:
                pass
        context = "\n\n".join(context_parts)

        first_message = (
            f"{system_prompt}\n\n"
            f"--- CONTEXTE DU COURS ---\n{context}\n\n"
            f"--- SLIDE ACTIVE ---\n"
            f"Slide {section.number} — {section.title}\n"
            f"{section.raw_markdown}\n\n"
            "Commence par faire une synthèse concise (3-5 phrases) de cette slide."
        )
        history.append({"role": "user", "content": first_message})

        if multi_turn_fn is None:
            add_bubble("assistant", "⚠ Aucune clé API configurée. Ouvrez ⚙ pour configurer le LLM.")
            return

        loading = ctk.CTkLabel(
            chat_frame, text="…",
            text_color=TEXT_DIM, font=FONT_SMALL, anchor="w",
        )
        loading.pack(fill="x", padx=8, pady=2)

        def run():
            try:
                reply = multi_turn_fn(history)
            except Exception as exc:
                reply = f"⚠ Erreur : {exc}"
            modal.after(0, lambda: _on_reply(reply, loading))

        threading.Thread(target=run, daemon=True).start()

    modal.after(100, init_chat)

def _append_note_to_file(self, path: Path, slide_number: int, note_text: str) -> None:
    """Append an AI note as a callout block under the target slide in the .md file."""
    content = path.read_text(encoding="utf-8")
    lines = content.splitlines()
    slide_header_prefix = f"## Slide {slide_number} —"

    insert_idx = len(lines)
    in_slide = False
    for i, line in enumerate(lines):
        if line.startswith(slide_header_prefix):
            in_slide = True
        elif in_slide and line.startswith("## Slide "):
            insert_idx = i
            break

    today = date.today().strftime("%Y-%m-%d")
    note_lines = ["", f"> **[Note - {today}]:** {note_text.splitlines()[0]}"]
    for extra_line in note_text.splitlines()[1:]:
        note_lines.append(f"> {extra_line}")

    lines[insert_idx:insert_idx] = note_lines
    path.write_text("\n".join(lines), encoding="utf-8")
```

- [ ] **Step 2 : Lancer les tests smoke**

```
pytest tests/test_notes_view_smoke.py -v
```
Résultat attendu : PASS.

- [ ] **Step 3 : Commit**

```bash
git add ui/notes_view.py
git commit -m "feat: add multi-turn chat modal with AI note generation to NotesView"
```

---

## Task 10 : Sidebar — bouton Notes

**Files:**
- Modify: `ui/sidebar.py`

- [ ] **Step 1 : Modifier `ui/sidebar.py`**

Dans `_build`, remplacer le bloc `nav` (2 colonnes) par 3 colonnes :

```python
# Avant :
nav.columnconfigure((0, 1), weight=1)

self._btn_quizzes = ctk.CTkButton(
    nav, text="📚 Quizzes", ...
    command=lambda: self._switch_mode("quizzes"),
)
self._btn_quizzes.grid(row=0, column=0, padx=(0, 2), sticky="ew")

self._btn_import = ctk.CTkButton(
    nav, text="📥 Importer", ...
    command=lambda: self._switch_mode("import"),
)
self._btn_import.grid(row=0, column=1, padx=(2, 0), sticky="ew")
```

```python
# Après :
nav.columnconfigure((0, 1, 2), weight=1)

self._btn_quizzes = ctk.CTkButton(
    nav, text="📚 Quizzes",
    font=FONT_SIDEBAR,
    fg_color=ACCENT, hover_color=ACCENT_HOVER,
    text_color=TEXT_PRIMARY,
    command=lambda: self._switch_mode("quizzes"),
)
self._btn_quizzes.grid(row=0, column=0, padx=(0, 1), sticky="ew")

self._btn_notes = ctk.CTkButton(
    nav, text="📝 Notes",
    font=FONT_SIDEBAR,
    fg_color="transparent", hover_color=SIDEBAR_HOVER,
    text_color=TEXT_SECONDARY,
    border_width=1, border_color="#2a3347",
    command=lambda: self._switch_mode("notes"),
)
self._btn_notes.grid(row=0, column=1, padx=1, sticky="ew")

self._btn_import = ctk.CTkButton(
    nav, text="📥 Importer",
    font=FONT_SIDEBAR,
    fg_color="transparent", hover_color=SIDEBAR_HOVER,
    text_color=TEXT_SECONDARY,
    border_width=1, border_color="#2a3347",
    command=lambda: self._switch_mode("import"),
)
self._btn_import.grid(row=0, column=2, padx=(1, 0), sticky="ew")
```

Remplacer entièrement `_switch_mode` et `set_mode` :
```python
def _switch_mode(self, mode: str) -> None:
    self._apply_mode_style(mode)
    self._on_mode_changed(mode)

def set_mode(self, mode: str) -> None:
    self._apply_mode_style(mode)

def _apply_mode_style(self, mode: str) -> None:
    active   = {"fg_color": ACCENT,        "text_color": TEXT_PRIMARY,   "border_width": 0}
    inactive = {"fg_color": "transparent", "text_color": TEXT_SECONDARY, "border_width": 1,
                "border_color": "#2a3347"}
    self._btn_quizzes.configure(**(active if mode == "quizzes" else inactive))
    self._btn_notes.configure(**(active if mode == "notes" else inactive))
    self._btn_import.configure(**(active if mode == "import" else inactive))
```

- [ ] **Step 2 : Lancer les tests**

```
pytest tests/ -v
```
Résultat attendu : tous les tests PASS (sidebar n'a pas de tests unitaires — vérification manuelle).

- [ ] **Step 3 : Commit**

```bash
git add ui/sidebar.py
git commit -m "feat: add Notes mode button to sidebar"
```

---

## Task 11 : AppWindow — câblage complet

**Files:**
- Modify: `ui/app_window.py`

- [ ] **Step 1 : Modifier `ui/app_window.py`**

Ajouter les imports en tête du fichier :
```python
from core.prompt_manager import PromptManager
from core.llm_client import make_claude_fn, make_multi_turn_fn
from ui.notes_view import NotesView
```

Dans `__init__`, après `self._validator = QuizValidator()` :
```python
self._prompt_mgr = PromptManager()
```

Dans `_build`, ajouter `NotesView` après `self._import_view` :
```python
self._notes_view = NotesView(
    self,
    get_claude_fn=self._get_claude_fn,
    get_all_md_paths=self._get_all_md_paths,
    get_multi_turn_fn=self._get_multi_turn_fn,
    get_system_prompt=self._get_notes_system_prompt,
)
self._notes_view.grid(row=0, column=1, sticky="nsew")
self._notes_view.grid_remove()
```

Modifier `_on_mode_changed` :
```python
def _on_mode_changed(self, mode: str) -> None:
    self._import_view.grid_remove()
    self._quiz_view.grid_remove()
    self._notes_view.grid_remove()
    if mode == "quizzes":
        self._quiz_view.grid()
    elif mode == "notes":
        self._notes_view.grid()
        if self._current_course_path:
            self._notes_view.set_course(self._current_course_path)
    else:
        self._import_view.grid()
        self._import_view.refresh_courses()
```

Modifier `_on_quiz_selected` pour mettre à jour notes si mode actif :
```python
def _on_quiz_selected(self, course_path: str, quiz_path: str):
    self._current_course_path = course_path
    self._current_quiz_path = quiz_path
    meta, questions = self._fm.load_quiz(quiz_path)
    self._current_meta = meta
    self._current_questions = questions
    self._current_issues = self._validator.validate(meta, questions)
    self._load_session()
```
*(inchangé — `_notes_view.set_course` est appelé lors du switch de mode)*

Ajouter les méthodes suivantes dans `AppWindow` :
```python
def _get_multi_turn_fn(self):
    cfg = self._llm_cfg.load()
    api_key = self._llm_cfg.get_api_key(cfg.provider)
    if not api_key:
        return None
    return make_multi_turn_fn(cfg, api_key)

def _get_notes_system_prompt(self) -> str:
    try:
        return self._prompt_mgr.load("Assistant notes")
    except Exception:
        return ""

def _get_all_md_paths(self) -> list:
    from pathlib import Path
    if not self._current_course_path:
        return []
    cours_dir = Path(self._current_course_path) / "03_COURS"
    if not cours_dir.exists():
        return []
    return sorted(cours_dir.glob("*.md"))
```

- [ ] **Step 2 : Lancer tous les tests**

```
pytest tests/ -v
```
Résultat attendu : tous les tests PASS.

- [ ] **Step 3 : Vérification manuelle**

```bash
python main.py
```
- Cliquer **📝 Notes** dans la sidebar → la vue Notes apparaît
- Connecter un cours → le dropdown se peuple avec les fichiers .md
- Sélectionner un fichier → le contenu se rend avec les slides
- Cliquer **+ note** sur une slide → la modale de chat s'ouvre
- Sans clé API : message d'erreur dans le chat (pas de crash)
- Avec clé API : la synthèse IA s'affiche automatiquement
- Ctrl+F → barre de recherche apparaît
- Ctrl+S → sauvegarde le bloc en édition

- [ ] **Step 4 : Commit**

```bash
git add ui/app_window.py
git commit -m "feat: wire NotesView, PromptManager, and multi-turn chat into AppWindow"
```

---

## Task 12 : MdSynthesizer — externaliser le prompt

**Files:**
- Modify: `core/md_synthesizer.py`
- Modify: `ui/import_view.py`
- Modify: `ui/app_window.py`

- [ ] **Step 1 : Écrire le test**

```python
# tests/test_md_synthesizer_prompt.py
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
```

- [ ] **Step 2 : Lancer le test — vérifier qu'il échoue**

```
pytest tests/test_md_synthesizer_prompt.py -v
```
Résultat attendu : FAIL (`synthesis_prompt` n'est pas encore un paramètre).

- [ ] **Step 3 : Modifier `core/md_synthesizer.py`**

Remplacer la signature de `synthesize` :
```python
# Avant :
def synthesize(
    self,
    txt_path: str,
    course_path: str,
    claude_fn: Callable[[str], str],
    force: bool = False,
    progress_cb: Callable[[int, int], None] | None = None,
) -> SynthesisResult:
```

```python
# Après :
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

def synthesize(
    self,
    txt_path: str,
    course_path: str,
    claude_fn: Callable[[str], str],
    force: bool = False,
    progress_cb: Callable[[int, int], None] | None = None,
    synthesis_prompt: str | None = None,
) -> SynthesisResult:
```

Dans le corps de `synthesize`, remplacer le bloc `prompt = (...)` (lignes 77–87) par :
```python
template = synthesis_prompt if synthesis_prompt else _DEFAULT_SYNTHESIS_PROMPT
prompt = template.replace("{N}", n).replace("{content}", contenu)
```

- [ ] **Step 4 : Modifier `ui/app_window.py` pour passer le prompt**

Dans `_build`, modifier `ImportView` :
```python
self._import_view = ImportView(
    self,
    get_courses=self._sidebar.get_connected_paths,
    get_claude_fn=self._get_claude_fn,
    get_synthesis_prompt=self._get_synthesis_prompt,
)
```

Ajouter la méthode :
```python
def _get_synthesis_prompt(self) -> str:
    try:
        return self._prompt_mgr.load("Synthèse slides")
    except Exception:
        return ""
```

- [ ] **Step 5 : Modifier `ui/import_view.py`**

Ajouter `get_synthesis_prompt` dans le constructeur :
```python
# Avant :
def __init__(
    self,
    parent,
    get_courses: Callable[[], list[str]],
    get_claude_fn: Callable[[], Callable[[str], str] | None],
    **kwargs,
):
    ...
    self._get_claude_fn = get_claude_fn
```

```python
# Après :
def __init__(
    self,
    parent,
    get_courses: Callable[[], list[str]],
    get_claude_fn: Callable[[], Callable[[str], str] | None],
    get_synthesis_prompt: Callable[[], str] | None = None,
    **kwargs,
):
    ...
    self._get_claude_fn = get_claude_fn
    self._get_synthesis_prompt = get_synthesis_prompt
```

Dans la méthode `_run`, passer le prompt lors de l'appel à `synthesizer.synthesize` :
```python
# Avant :
synth_result = synthesizer.synthesize(
    txt_path=txt_path,
    course_path=course_path,
    claude_fn=claude_fn,
    force=force,
    progress_cb=lambda n, total: self.after(...),
)
```

```python
# Après :
synthesis_prompt = (
    self._get_synthesis_prompt() if self._get_synthesis_prompt else ""
) or None

synth_result = synthesizer.synthesize(
    txt_path=txt_path,
    course_path=course_path,
    claude_fn=claude_fn,
    force=force,
    progress_cb=lambda n, total: self.after(
        0, lambda n=n, t=total: self._update_bar2(n, t)
    ),
    synthesis_prompt=synthesis_prompt,
)
```

- [ ] **Step 6 : Lancer tous les tests**

```
pytest tests/ -v
```
Résultat attendu : tous les tests PASS, y compris `test_md_synthesizer_prompt.py`.

- [ ] **Step 7 : Vérification manuelle**

```bash
python main.py
```
- Ouvrir ⚙ → Onglet Prompts → modifier "Synthèse slides" → Sauvegarder
- Aller dans l'onglet Import, importer un PDF
- Vérifier que le prompt personnalisé est utilisé (inspecter le fichier .md généré)

- [ ] **Step 8 : Commit final**

```bash
git add core/md_synthesizer.py ui/import_view.py ui/app_window.py tests/test_md_synthesizer_prompt.py
git commit -m "feat: externalize synthesis prompt — MdSynthesizer accepts synthesis_prompt parameter"
```

---

## Récapitulatif des corrections appliquées

| Correction | Problème original | Solution dans ce plan |
|---|---|---|
| #1 `get_system_prompt` | Plans 1 & 2 : le câblage n'était pas défini | `PROMPT_REGISTRY` inclut `"Assistant notes": "notes_chat.md"` ; `AppWindow._get_notes_system_prompt()` appelle `PromptManager.load("Assistant notes")` |
| #2 `notes_view.py` dual modification | Plans 1 & 3 modifient le même fichier sur des branches différentes | `notes_view.py` est créé une seule fois (Tasks 7+9) avec toutes les fonctionnalités intégrées |
| #3 `MarkdownEditorWidget` non défini | Plan 2 référence un widget non existant dans Plan 3 | L'onglet Prompts utilise `CTkTextbox` définitivement — pas d'intégration renderer |
| #4 Type `section` / ordre | Plan 1 avant Plan 3 → `SlideBlock` non défini | `BlockParser` et `SlideBlock` créés en Task 1 ; `NotesView._open_chat_modal(section: SlideBlock)` utilise ce type directement |

## Ordre de validation final

```
pytest tests/ -v
python main.py
```

Flux complet à tester :
1. Ouvrir un cours → mode Notes → sélectionner un .md → voir slides rendues
2. Ctrl+F → chercher un mot → naviguer ↑↓
3. Cliquer sur une slide → édition inline → Ctrl+S → vérifier sauvegarde fichier
4. Cliquer **+ note** → chat s'ouvre → synthèse IA → "Enregistrer comme note" → note apparaît dans le .md
5. Ouvrir ⚙ → Prompts → modifier "Assistant notes" → relancer le chat → vérifier nouveau comportement IA
6. Onglet Import → importer un PDF → vérifier que le prompt de synthèse personnalisé est utilisé
