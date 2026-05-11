# Phase 1: Quiz Start Page + Configuration - Context

**Gathered:** 2026-05-11
**Status:** Ready for planning

<domain>
## Phase Boundary

When a user clicks a quiz template in the sidebar, a dedicated setup screen opens instead of immediately launching the quiz. The screen shows the quiz name and available question count, lets the student configure their session (question count, order, type filter, difficulty filter, correction timing), and starts the quiz on "Start Quiz". This phase does not touch post-quiz recap or results.

</domain>

<decisions>
## Implementation Decisions

### View Integration
- **D-01:** `QuizSetupView` is a new 4th view slot in `AppWindow` — instantiated in `AppWindow._build()` alongside `QuizView`, `ImportView`, and `NotesView`, shown/hidden via `grid_remove/grid`
- **D-02:** `AppWindow._on_quiz_selected` shows `QuizSetupView` (not `QuizView`) after data loads; `QuizSetupView` calls back into `AppWindow` with chosen config to trigger `_load_session`

### Question Count Picker
- **D-03:** Bidirectional slider + number entry: moving the slider updates the entry, typing in the entry updates the slider
- **D-04:** Count is derived from `len(filtered_questions)` — the actual number of items loaded from the JSON file — never from quiz metadata fields (which may be inaccurate)
- **D-05:** Default is all questions (slider at max / entry shows full filtered count)
- **D-06:** The available count updates live when the student changes type or difficulty filters — the slider max adjusts accordingly

### Config Persistence
- **D-07:** Setup screen always opens with defaults (all questions, random order, all types, all difficulties, show-after) — no persistence from previous sessions
- **D-08:** Settings are session-only; they are NOT saved back to the config file when the student launches the quiz

### Start Page Layout
- **D-09:** Card-style header at top showing quiz name + total question count
- **D-10:** Config options stacked below the header: order (random/original), correction timing (during/after), difficulty filter checkboxes, question type filter checkboxes, question count picker (slider + entry)
- **D-11:** "Start Quiz" button at the bottom
- **D-12:** No last score shown on the setup screen

### Claude's Discretion
- Exact visual styling of the header card (colors, padding, typography — follow existing `ui/theme.py` tokens)
- Whether the question count picker shows as "X questions" or "X of N questions" in the label
- Error state if filtered count reaches 0 (all filters exclude everything) — disable Start Quiz and show a message

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Existing view management pattern
- `ui/app_window.py` — `_build()`, `_on_quiz_selected()`, `_on_quiz_data_ready()`, `_load_session()`, `_on_mode_changed()` — understand how views are stacked and how quiz data flows into a session

### Existing config / settings
- `ui/settings_panel.py` — full SettingsPanel implementation; the config options on the setup screen replace this panel; reuse `get_settings()` dict schema (`randomize_order`, `correction_mode`, `difficulties`, `question_types`) for compatibility with `_load_session`
- `ui/sidebar.py` — `_build()` and `_settings_panel` usage — understand what will be removed in Phase 2

### Data model
- `core/models.py` — `Question`, `Session`, `ShuffledQuestion` dataclasses
- `core/quiz_engine.py` — `QuizEngine.prepare()` signature; this is what `_load_session` calls after config is collected

### Filtering logic
- `ui/app_window.py` — `_apply_filters()` — this method must be reusable from the setup screen to compute the live filtered count as the student adjusts filters

### Theme tokens
- `ui/theme.py` — all color/font tokens; new view must use these exclusively

No external specs — requirements are fully captured in decisions above.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `ui/settings_panel.py` `SettingsPanel` — the exact config options (order, correction, difficulty, type) already exist as a working widget; the start page adapts this into its own layout rather than embedding SettingsPanel directly
- `AppWindow._apply_filters(questions, settings)` — already filters by difficulty and type; can be called from the setup screen to compute the live available question count

### Established Patterns
- View stacking: `widget.grid_remove()` / `widget.grid()` — all views use this; `QuizSetupView` follows the same pattern
- Background thread + `after(0, callback)` — used for quiz loading; setup screen appears after `_on_quiz_data_ready` fires (data is already loaded in memory at that point, no additional threading needed for the setup screen itself)
- Theme tokens from `ui/theme.py` — all UI uses these imports; new view must follow suit
- `get_settings()` dict schema `{"randomize_order": bool, "correction_mode": str, "difficulties": list, "question_types": list}` — `_load_session` consumes this; setup screen must produce a dict with the same schema (plus `question_count: int`)

### Integration Points
- `AppWindow._on_quiz_data_ready` — currently calls `_load_session` directly; this becomes the handoff point: instead of calling `_load_session`, show `QuizSetupView` with the loaded questions
- `QuizSetupView` on "Start Quiz" click → calls a callback (e.g. `on_start`) that `AppWindow` provides → `AppWindow` calls `_load_session` with the selected config
- `Sidebar._fill_course_content` — quiz buttons call `self._on_quiz_selected(cp, qp)` unchanged; the interception happens in `AppWindow`, not in `Sidebar`

</code_context>

<specifics>
## Specific Ideas

- Slider and number entry are bidirectionally synced — changing either one updates the other immediately
- Question count reflects the filtered pool dynamically: if student checks "MCQ only" and there are 30 MCQs out of 50, the slider max becomes 30 and the count label shows 30
- The question count in the header is always `len(all_questions_in_file)` (total available), not a metadata field

</specifics>

<deferred>
## Deferred Ideas

- None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-quiz-start-page-configuration*
*Context gathered: 2026-05-11*
