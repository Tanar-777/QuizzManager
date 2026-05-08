<!-- GSD:project-start source:PROJECT.md -->
## Project

**QuizManager**

A Python desktop application (customtkinter) for exam preparation. Students load quiz templates from their course directories, configure and run quiz sessions, and review their results. The app also includes LLM-powered tools for question generation, note synthesis, and a notes chat feature.

**Core Value:** A student can open any quiz template, configure exactly how they want to practice it, take the quiz, and immediately understand what they got wrong — all without leaving the app.

### Constraints

- **Tech stack:** Python + customtkinter — no new UI framework
- **Architecture:** New views follow existing MVC pattern; no new core business logic paradigm
- **Data:** No database — all state in memory during session, persisted to JSON files
<!-- GSD:project-end -->

<!-- GSD:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- Python 3.x - Core application logic, backend services, desktop UI
## Runtime
- Python runtime (version unspecified in configuration files)
- pip (PEP 508 standard)
- Lockfile: `requirements.txt` (simple flat list, not pinned versions)
## Frameworks
- CustomTkinter 5.2.0+ - Desktop GUI framework (Tkinter wrapper with modern theming)
- pytest 8.0.0+ - Unit and integration test framework
- Config: `pytest.ini`
- None detected (no build tooling, runs directly as Python)
## Key Dependencies
- `customtkinter>=5.2.0` - Modern Tkinter-based GUI with theming and widgets
- `pymupdf>=1.24.0` (fitz) - PDF text extraction and image rendering
- `httpx>=0.27.0` - Async/sync HTTP client for LLM API calls
- `keyring>=24.0.0` - System keyring integration for secure credential storage
- `Pillow>=10.0.0` - Image processing and PIL support
- `pytest>=8.0.0` - Test runner and framework
## Configuration
- Platform-specific config storage:
- Config managed by `ConfigManager` in `core/config_manager.py`
- Settings include: theme, quiz correction mode, question types, difficulty filters
- Stored in same config file under `llm` key
- Supports multiple providers: Anthropic (primary), OpenAI-compatible APIs
- Default model: `claude-sonnet-4-6`
- API keys stored in system keyring (via `keyring` library)
- No build configuration files detected
- Direct Python execution: `python main.py`
## Platform Requirements
- Python 3.x (version constraint not specified)
- Windows/Linux/macOS (cross-platform via pathlib)
- System keyring backend (Windows Credential Manager, macOS Keychain, Linux Secret Service)
- Same as development (desktop application)
- Requires working system keyring for API key storage
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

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
## Module Pattern
- **Dataclasses** for pure data models (`Question`, `Session`, `ShuffledQuestion` in `core/models.py`)
- **Manager classes** for stateful behavior (`FileManager`, `ConfigManager`, `LLMClient`)
- **Abstract Base Classes** for polymorphic rendering (`QuestionRenderer` in `ui/renderers/base.py`)
- **Factory functions** for creating callables (callbacks, on-click handlers)
## Imports
## Error Handling
- Prefer specific exception types over bare `except Exception`
- Graceful degradation: log + continue where possible rather than crash
- UI errors surfaced via dialog/error panel, not raw tracebacks
- Background thread errors caught and routed to main thread via `after()` callback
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
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

## Pattern Overview
- Clear separation between core business logic (`core/`), UI presentation (`ui/`), and application state management
- Event-driven communication between layers via callbacks
- Stateful session management for quiz execution with filtering and validation
- Threading for I/O operations (file loading, LLM calls) to prevent UI blocking
- Plugin-based renderer system for extensible question type support
## Layers
- Purpose: Handle quiz data processing, validation, persistence, and LLM integration
- Location: `core/`
- Contains: Models, engines, validators, file I/O, configuration management, LLM clients
- Depends on: Standard library, third-party packages (httpx, fitz, keyring)
- Used by: UI layer via AppWindow
- Purpose: Render interactive quiz interface, manage user input, display results
- Location: `ui/`
- Contains: Views (AppWindow, QuizView, NotesView, ImportView, Sidebar), renderers, theme configuration
- Depends on: customtkinter, core layer, theme system
- Used by: main.py entry point
- Purpose: Coordinate between views, manage quiz/course selection, handle session lifecycle
- Location: `ui/app_window.py`
- Manages: Current quiz path, loaded questions, validation issues, current session, user settings
## Data Flow
- Configuration persisted via ConfigManager to platform-specific JSON location
- Quiz metadata and questions loaded from JSON template files
- Session state held in memory (answers, question order, started_at timestamp)
- Results saved to Response JSON files after completion
- Theme applied at startup before UI modules import (prevents initialization bugs)
## Key Abstractions
- Purpose: Represent a quiz question with metadata
- Files: `core/models.py`
- Fields: id, question_type, difficulty, bloom_level, topic, question text, options, explanation
- Used by: FileManager (JSON deserializer), QuizEngine (shuffling), Validators, Renderers
- Purpose: Encapsulate active quiz state
- Files: `core/models.py`
- Contains: quiz_path, quiz_meta, ShuffledQuestion list, answers dict, started_at
- Lifecycle: Created by QuizEngine.prepare(), held in AppWindow, updated on user answers, evaluated at end
- Purpose: Abstract interface for rendering different question types
- Files: `ui/renderers/base.py` (abstract), `ui/renderers/mcq_renderer.py`, `ui/renderers/open_renderer.py`
- Methods: render(parent, ShuffledQuestion) → CTkFrame, get_answer() → Optional[int], show_correction(correct_index)
- Pattern: Concrete renderers store UI widget references and answer state
- Purpose: Handle all file I/O for courses, quizzes, and results
- Files: `core/file_manager.py`
- Responsibilities: Scan course directories, load quiz JSON, deserialize to Question objects, save responses, fetch last scores
- Convention: Quiz templates at `{course}/04_EXERCICES/templates/*.json`, results at `{course}/04_EXERCICES/Réponses/`
- Purpose: Persist application settings to platform-specific location
- Files: `core/config_manager.py`
- Stores: Connected course paths, UI settings (theme, randomize, correction mode, difficulty/type filters)
- Platform: Windows → `AppData/Local/QuizManager/`, Unix → `~/.config/quizmanager/`
## Entry Points
- Location: `main.py`
- Triggers: User runs application (`python main.py`)
- Responsibilities: Configure logging, apply saved theme, instantiate AppWindow, start mainloop
- Location: `ui/app_window.py`
- Initializes: FileManager, QuizEngine, ConfigManager, QuizValidator, LLMConfigManager
- Builds UI layout (Sidebar, QuizView, ImportView, NotesView stacked)
- Restores user config (connected courses, saved settings)
- Location: `ui/app_window.py`
- Triggered: User clicks quiz in Sidebar
- Spawns background thread → FileManager.load_quiz() → validate → engine.prepare() → render
- Location: `ui/app_window.py`
- Triggered: User switches between Quiz/Import/Notes modes via Sidebar buttons
- Hides/shows appropriate view (grid_remove/grid)
## Error Handling
- FileManager methods raise OSError/JSONDecodeError on file issues; caught in background threads and displayed as error dialog via `_quiz_view.show_error()`
- QuizValidator produces ValidationIssue list (non-fatal); displayed in quiz header for user awareness
- QuestionRenderer falls back to UnsupportedRenderer for unknown question types rather than crash
- LLM integration failures handled with stub_claude_fn placeholder; ImportView/NotesView continue with reduced functionality
- FileNotFoundError during course scan logged but doesn't block other courses
## Cross-Cutting Concerns
- FileManager validates JSON structure during deserialization (raises JSONDecodeError)
- QuizValidator checks semantic rules (missing fields, insufficient options, unknown types)
- ConfigManager validates config format on load and merges with defaults
<!-- GSD:architecture-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd:quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd:debug` for investigation and bug fixing
- `/gsd:execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd:profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
