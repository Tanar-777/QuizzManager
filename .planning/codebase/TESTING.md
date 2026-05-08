# Testing

**Analysis Date:** 2026-05-08

## Framework

- **pytest** — configured in `pytest.ini` with `testpaths = tests/`
- **unittest.mock** — `patch()` / `MagicMock` for external dependencies
- No additional testing libraries (no pytest-mock, no coverage plugin configured)

## Structure

```
tests/
├── test_models.py                  # Question/Session dataclass validation
├── test_quiz_engine.py             # Session creation, shuffling, evaluation
├── test_file_manager.py            # Course/quiz JSON I/O, results saving
├── test_config_manager.py          # Settings persistence and migration
├── test_connection_tester.py       # LLM connectivity diagnostic
├── test_llm_client_multi_turn.py   # Multi-turn LLM conversation logic
├── test_llm_config.py              # API key management (keyring mocked)
├── test_md_block_parser.py         # Markdown block parsing correctness
├── test_md_synthesizer_prompt.py   # Synthesis prompt construction
├── test_prompt_manager.py          # Prompt template loading/fallback
├── test_quiz_view_smoke.py         # QuizView instantiation smoke test
├── test_md_renderer_smoke.py       # MDRenderer instantiation smoke test
├── test_note_widgets_smoke.py      # NoteWidgets instantiation smoke test
├── test_note_search_smoke.py       # NoteSearch instantiation smoke test
├── test_notes_view_smoke.py        # NotesView instantiation smoke test
└── test_theme.py                   # Theme token structure
```

**Total:** ~17 test files

## Test Naming

```python
def test_load_quiz_returns_questions():       # test_<function>_<scenario>
def test_evaluate_scores_correct_answers():
def test_config_merges_with_defaults():
```

Helper functions prefixed with `_`:

```python
def _make_question(**kwargs) -> Question:
    ...
```

## Fixtures & Test Data

- `tmp_path` (pytest built-in) for temporary directories in file I/O tests
- Inline JSON fixtures — small question/session objects constructed directly in tests
- Factory helpers (`_make_question()`) to reduce repetition

```python
def test_file_manager_saves_response(tmp_path):
    q = _make_question(id="q1", question_type="mcq")
    ...
```

## Mocking

External dependencies are mocked with `unittest.mock.patch`:

- **httpx** — mocked for all LLM client tests (no real network calls)
- **keyring** — mocked in `test_llm_config.py` to avoid OS keychain interactions
- **filesystem** — uses `tmp_path` rather than mocking `open()`

```python
@patch("core.llm_client.httpx.AsyncClient")
def test_send_message_calls_api(mock_client):
    ...
```

## Smoke Tests

UI modules are covered by smoke tests that only test instantiation (not interaction) to catch import errors and basic widget construction failures without requiring a display:

```python
def test_quiz_view_instantiates():
    root = ctk.CTk()
    view = QuizView(root)
    assert view is not None
    root.destroy()
```

## Assertions

Direct equality and `assert` statements — no third-party assertion helpers:

```python
assert result.score == 2
assert len(issues) == 0
assert question.difficulty in ("easy", "medium", "hard")
```

## Coverage

No explicit coverage target configured. Coverage measured informally. Key areas well-tested:
- ✓ Core data models
- ✓ Quiz engine (session creation, evaluation)
- ✓ File I/O (load/save)
- ✓ Configuration management
- ✓ LLM client (multi-turn, error cases)
- ✓ Markdown parsing
- ✓ Prompt management

**Gaps:**
- ✗ Exception handling edge cases in renderers
- ✗ Async race conditions (thread + UI)
- ✗ PDF corruption / malformed input
- ✗ Integration tests (no end-to-end flow tested)

## Running Tests

```bash
pytest              # run all tests
pytest tests/test_quiz_engine.py   # single module
pytest -v           # verbose output
```
