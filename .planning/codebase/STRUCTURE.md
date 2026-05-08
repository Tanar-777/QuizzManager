# Directory Structure

**Analysis Date:** 2026-05-08

## Top-Level Layout

```
QuizManager/
├── main.py                    # Entry point — logging setup, theme apply, AppWindow start
├── launch.bat                 # Windows launcher script
├── requirements.txt           # Python package dependencies
├── pytest.ini                 # Pytest configuration (testpaths = tests/)
├── README.md                  # Project overview
│
├── core/                      # Business logic layer (no UI dependencies)
│   ├── __init__.py
│   ├── models.py              # Question, Session, ShuffledQuestion dataclasses
│   ├── quiz_engine.py         # Session creation, shuffling, evaluation
│   ├── quiz_validator.py      # Structural/semantic quiz validation
│   ├── file_manager.py        # Course/quiz JSON I/O, results persistence
│   ├── config_manager.py      # App settings persistence (platform-aware)
│   ├── llm_client.py          # HTTP client for Claude/LLM API calls
│   ├── llm_config.py          # LLM config + keyring API key management
│   ├── prompt_manager.py      # Prompt template loading and resolution
│   ├── md_block_parser.py     # Markdown block parser for notes/synthesis
│   ├── md_synthesizer.py      # LLM-backed markdown synthesis
│   ├── pdf_extractor.py       # PDF → text extraction via PyMuPDF
│   └── connection_tester.py   # 5-step LLM connectivity diagnostic
│
├── ui/                        # Presentation layer (customtkinter)
│   ├── __init__.py
│   ├── app_window.py          # Root window + view coordinator (AppWindow)
│   ├── quiz_view.py           # Quiz rendering, session display, results
│   ├── sidebar.py             # Course/quiz tree + filter controls
│   ├── import_view.py         # PDF/JSON import UI
│   ├── notes_view.py          # Notes browser and LLM chat panel
│   ├── note_search.py         # Full-text note search widget
│   ├── note_widgets.py        # Reusable note display components
│   ├── md_renderer.py         # Markdown → CTk widget renderer
│   ├── settings_panel.py      # App settings UI panel
│   ├── llm_settings_modal.py  # LLM API key + model config dialog
│   ├── theme.py               # Token-based theme system
│   ├── components/
│   │   ├── __init__.py
│   │   └── virtual_scroll.py  # Virtual scroll container for large lists
│   └── renderers/             # Question type renderer plugins
│       ├── __init__.py
│       ├── base.py            # QuestionRenderer ABC
│       ├── mcq_renderer.py    # Multiple-choice renderer
│       ├── open_renderer.py   # Open-ended question renderer
│       └── unsupported_renderer.py  # Fallback for unknown types
│
├── tests/                     # pytest test suite
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_quiz_engine.py
│   ├── test_file_manager.py
│   ├── test_config_manager.py
│   ├── test_connection_tester.py
│   ├── test_llm_client_multi_turn.py
│   ├── test_llm_config.py
│   ├── test_md_block_parser.py
│   ├── test_md_synthesizer_prompt.py
│   ├── test_prompt_manager.py
│   ├── test_quiz_view_smoke.py
│   ├── test_md_renderer_smoke.py
│   ├── test_note_widgets_smoke.py
│   ├── test_note_search_smoke.py
│   ├── test_notes_view_smoke.py
│   └── test_theme.py
│
├── prompts/                   # Prompt templates for LLM features
│   ├── question_generator.md  # Active prompt (user-editable)
│   ├── notes_chat.md
│   ├── synthesis.md
│   └── defaults/              # Fallback default templates
│       ├── question_generator.md
│       ├── notes_chat.md
│       └── synthesis.md
│
├── Question_generators_prompt/  # Reference prompt docs / examples
│   ├── Questions prompt generator.md
│   └── generateur de question prompts.md
│
└── docs/                      # Internal design docs
    └── superpowers/
        ├── plans/
        └── specs/
```

## Key Locations

| What | Where |
|------|-------|
| Entry point | `main.py` |
| Root window | `ui/app_window.py` — `AppWindow` class |
| Data models | `core/models.py` — `Question`, `Session`, `ShuffledQuestion` |
| Quiz logic | `core/quiz_engine.py` — `QuizEngine` |
| File I/O | `core/file_manager.py` — `FileManager` |
| Settings persistence | `core/config_manager.py` — `ConfigManager` |
| Theme tokens | `ui/theme.py` |
| Renderer ABC | `ui/renderers/base.py` — `QuestionRenderer` |
| Quiz display | `ui/quiz_view.py` — `QuizView` |
| LLM client | `core/llm_client.py` — `LLMClient` |
| Prompt templates | `prompts/` (active), `prompts/defaults/` (fallback) |

## Naming Conventions

| Element | Convention | Example |
|---------|------------|---------|
| Python files | `snake_case.py` | `quiz_engine.py`, `file_manager.py` |
| Classes | `PascalCase` | `QuizEngine`, `AppWindow`, `MCQRenderer` |
| Functions/methods | `snake_case` | `load_quiz()`, `_on_quiz_selected()` |
| Private members | `_leading_underscore` | `_on_mode_changed`, `_apply_filters` |
| Constants | `UPPER_SNAKE_CASE` | `DEFAULT_TIMEOUT`, `CONFIG_DIR` |
| Test files | `test_<module>.py` | `test_file_manager.py` |
| Smoke tests | `test_<module>_smoke.py` | `test_quiz_view_smoke.py` |

## Course Data Conventions (External)

Quiz data lives outside the repo in user-managed course directories:

```
{course_root}/
└── 04_EXERCICES/
    ├── templates/
    │   └── *.json          # Quiz template files (loaded by FileManager)
    └── Réponses/
        └── *.json          # Results / response files (written by FileManager)
```

Config and course paths persisted to:
- **Windows:** `%LOCALAPPDATA%\QuizManager\config.json`
- **Unix:** `~/.config/quizmanager/config.json`
