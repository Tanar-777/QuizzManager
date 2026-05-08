# Architecture

**Analysis Date:** 2026-05-08

## Pattern Overview

**Overall:** Layered Model-View-Controller (MVC) with specialized modules for data processing and presentation.

**Key Characteristics:**
- Clear separation between core business logic (`core/`), UI presentation (`ui/`), and application state management
- Event-driven communication between layers via callbacks
- Stateful session management for quiz execution with filtering and validation
- Threading for I/O operations (file loading, LLM calls) to prevent UI blocking
- Plugin-based renderer system for extensible question type support

## Layers

**Core Layer (Business Logic):**
- Purpose: Handle quiz data processing, validation, persistence, and LLM integration
- Location: `core/`
- Contains: Models, engines, validators, file I/O, configuration management, LLM clients
- Depends on: Standard library, third-party packages (httpx, fitz, keyring)
- Used by: UI layer via AppWindow

**UI Layer (Presentation):**
- Purpose: Render interactive quiz interface, manage user input, display results
- Location: `ui/`
- Contains: Views (AppWindow, QuizView, NotesView, ImportView, Sidebar), renderers, theme configuration
- Depends on: customtkinter, core layer, theme system
- Used by: main.py entry point

**Application State (AppWindow):**
- Purpose: Coordinate between views, manage quiz/course selection, handle session lifecycle
- Location: `ui/app_window.py`
- Manages: Current quiz path, loaded questions, validation issues, current session, user settings

## Data Flow

**Quiz Loading Flow:**

1. User selects quiz from Sidebar via `_on_quiz_selected(course_path, quiz_path)`
2. AppWindow spawns background thread calling `FileManager.load_quiz(path)` → returns (meta, Questions list)
3. `QuizValidator.validate(meta, questions)` checks for structural issues
4. `QuizEngine.prepare(quiz_path, meta, questions, randomize_order)` creates Session with shuffled questions
5. QuizView renders Session via `load_session()`, which maps questions to QuestionRenderers
6. User answers are stored in Session.answers dict (question_id → selected_index)
7. On submission, `QuizEngine.evaluate(session)` produces results
8. FileManager persists results to JSON file

**Quiz Rendering Flow:**

1. QuizView receives Session with ShuffledQuestion list
2. For each ShuffledQuestion, selects appropriate QuestionRenderer based on question_type
3. Renderer subclass (MCQRenderer, OpenRenderer, etc.) implements abstract QuestionRenderer interface
4. Renderer.render() creates card widget hierarchy and binds answer callbacks
5. User interaction triggers `get_answer()` or `show_correction()` via renderer
6. Session.answers updated on each selection
7. Progressive rendering via after() callbacks for smooth UX with many questions

**Settings & Filtering Flow:**

1. Sidebar collects user settings (difficulty filter, question type, randomize order, correction mode)
2. AppWindow._apply_filters() filters Question list based on selected difficulties and types
3. Filtered list passed to QuizEngine.prepare() → creates filtered Session
4. QuizView renders filtered session

**State Management:**

- Configuration persisted via ConfigManager to platform-specific JSON location
- Quiz metadata and questions loaded from JSON template files
- Session state held in memory (answers, question order, started_at timestamp)
- Results saved to Response JSON files after completion
- Theme applied at startup before UI modules import (prevents initialization bugs)

## Key Abstractions

**Question (dataclass):**
- Purpose: Represent a quiz question with metadata
- Files: `core/models.py`
- Fields: id, question_type, difficulty, bloom_level, topic, question text, options, explanation
- Used by: FileManager (JSON deserializer), QuizEngine (shuffling), Validators, Renderers

**Session (dataclass):**
- Purpose: Encapsulate active quiz state
- Files: `core/models.py`
- Contains: quiz_path, quiz_meta, ShuffledQuestion list, answers dict, started_at
- Lifecycle: Created by QuizEngine.prepare(), held in AppWindow, updated on user answers, evaluated at end

**QuestionRenderer (ABC):**
- Purpose: Abstract interface for rendering different question types
- Files: `ui/renderers/base.py` (abstract), `ui/renderers/mcq_renderer.py`, `ui/renderers/open_renderer.py`
- Methods: render(parent, ShuffledQuestion) → CTkFrame, get_answer() → Optional[int], show_correction(correct_index)
- Pattern: Concrete renderers store UI widget references and answer state

**FileManager:**
- Purpose: Handle all file I/O for courses, quizzes, and results
- Files: `core/file_manager.py`
- Responsibilities: Scan course directories, load quiz JSON, deserialize to Question objects, save responses, fetch last scores
- Convention: Quiz templates at `{course}/04_EXERCICES/templates/*.json`, results at `{course}/04_EXERCICES/Réponses/`

**ConfigManager:**
- Purpose: Persist application settings to platform-specific location
- Files: `core/config_manager.py`
- Stores: Connected course paths, UI settings (theme, randomize, correction mode, difficulty/type filters)
- Platform: Windows → `AppData/Local/QuizManager/`, Unix → `~/.config/quizmanager/`

## Entry Points

**main.py:**
- Location: `main.py`
- Triggers: User runs application (`python main.py`)
- Responsibilities: Configure logging, apply saved theme, instantiate AppWindow, start mainloop

**AppWindow.__init__:**
- Location: `ui/app_window.py`
- Initializes: FileManager, QuizEngine, ConfigManager, QuizValidator, LLMConfigManager
- Builds UI layout (Sidebar, QuizView, ImportView, NotesView stacked)
- Restores user config (connected courses, saved settings)

**_on_quiz_selected callback:**
- Location: `ui/app_window.py`
- Triggered: User clicks quiz in Sidebar
- Spawns background thread → FileManager.load_quiz() → validate → engine.prepare() → render

**_on_mode_changed callback:**
- Location: `ui/app_window.py`
- Triggered: User switches between Quiz/Import/Notes modes via Sidebar buttons
- Hides/shows appropriate view (grid_remove/grid)

## Error Handling

**Strategy:** Layered validation with graceful degradation

**Patterns:**
- FileManager methods raise OSError/JSONDecodeError on file issues; caught in background threads and displayed as error dialog via `_quiz_view.show_error()`
- QuizValidator produces ValidationIssue list (non-fatal); displayed in quiz header for user awareness
- QuestionRenderer falls back to UnsupportedRenderer for unknown question types rather than crash
- LLM integration failures handled with stub_claude_fn placeholder; ImportView/NotesView continue with reduced functionality
- FileNotFoundError during course scan logged but doesn't block other courses

## Cross-Cutting Concerns

**Logging:** Standard Python logging module configured in main.py with both console and file handlers (quizmanager_debug.log)

**Validation:** Multi-stage approach:
- FileManager validates JSON structure during deserialization (raises JSONDecodeError)
- QuizValidator checks semantic rules (missing fields, insufficient options, unknown types)
- ConfigManager validates config format on load and merges with defaults

**Authentication:** LLMConfigManager handles API key retrieval from system keyring; requests to Claude/LLM APIs require valid key stored via UI settings modal

**Theme:** Centralized theme system in `ui/theme.py` with token-based design; applied at startup and can be switched via settings without restart (partial — full reload needed for some components)
