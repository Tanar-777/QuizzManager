# Code Conventions

**Analysis Date:** 2026-05-08

## Naming

| Element | Convention | Example |
|---------|------------|---------|
| Files/modules | `snake_case` | `quiz_engine.py`, `file_manager.py` |
| Classes | `PascalCase` | `QuizEngine`, `MCQRenderer`, `AppWindow` |
| Functions/methods | `snake_case` | `load_quiz()`, `prepare()`, `get_answer()` |
| Private members | `_leading_underscore` | `_on_quiz_selected()`, `_apply_filters()` |
| Constants | `UPPER_SNAKE_CASE` | `DEFAULT_TIMEOUT`, `CONFIG_DIR` |
| Test helpers | `_helper_name()` | `_make_question()`, `_build_session()` |

## Type Hints

Mandatory on all function signatures. Modern union syntax (`X | Y`) used throughout:

```python
def load_quiz(path: Path) -> tuple[dict, list[Question]]:
    ...

def validate(meta: dict, questions: list[Question]) -> list[ValidationIssue]:
    ...

def get_answer() -> int | None:
    ...
```

Return type annotations always present. `Optional[X]` replaced with `X | None`.

## Module Pattern

- **Dataclasses** for pure data models (`Question`, `Session`, `ShuffledQuestion` in `core/models.py`)
- **Manager classes** for stateful behavior (`FileManager`, `ConfigManager`, `LLMClient`)
- **Abstract Base Classes** for polymorphic rendering (`QuestionRenderer` in `ui/renderers/base.py`)
- **Factory functions** for creating callables (callbacks, on-click handlers)

```python
@dataclass
class Question:
    id: str
    question_type: str
    difficulty: str
    ...
```

## Imports

Organised in 4 sections (PEP 8), separated by blank lines:

```python
# 1. Future
from __future__ import annotations

# 2. Standard library
import json
from pathlib import Path
from typing import TYPE_CHECKING

# 3. Third-party
import customtkinter as ctk
import httpx

# 4. Local
from core.models import Question, Session
from core.file_manager import FileManager
```

No circular dependencies — `core/` never imports from `ui/`.

## Error Handling

- Prefer specific exception types over bare `except Exception`
- Graceful degradation: log + continue where possible rather than crash
- UI errors surfaced via dialog/error panel, not raw tracebacks
- Background thread errors caught and routed to main thread via `after()` callback

```python
try:
    meta, questions = self._file_manager.load_quiz(path)
except (OSError, json.JSONDecodeError) as e:
    self._quiz_view.show_error(str(e))
    return
```

## Function Style

- Small functions (10–30 lines typical)
- Single responsibility
- Callbacks passed as parameters (not global state)
- Side-effecting methods on `self` prefixed with `_` if internal

## Comments

- Explain **why**, not what (well-named identifiers carry the what)
- Minimal docstrings — only on factory functions and non-obvious ABCs
- No multi-line comment blocks

## Threading

- I/O operations (file load, LLM calls) run in `threading.Thread`
- Results posted back to main thread via `widget.after(0, callback)`
- No shared mutable state between threads; results passed as closure arguments
