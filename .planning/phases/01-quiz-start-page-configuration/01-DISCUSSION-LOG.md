# Phase 1: Quiz Start Page + Configuration - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-05-11
**Phase:** 01-quiz-start-page-configuration
**Areas discussed:** View integration, Config persistence, Question count picker, Start page layout

---

## View Integration

| Option | Description | Selected |
|--------|-------------|----------|
| New 4th view slot | QuizSetupView gets its own grid slot in AppWindow alongside QuizView/ImportView/NotesView — clean separation, consistent with existing pattern | ✓ |
| Embedded inside QuizView | QuizView handles both the setup screen and the quiz itself internally, switching between two sub-states | |
| You decide | Claude picks the cleanest approach based on the architecture | |

**User's choice:** New 4th view slot
**Notes:** Consistent with how ImportView and NotesView are managed.

---

## Config Persistence

### Defaults

| Option | Description | Selected |
|--------|-------------|----------|
| Global last-used settings | Show whatever settings the student used last time (any quiz) — consistent with how SettingsPanel currently works | |
| Per-quiz memory | Remember the last config used specifically for this quiz template | |
| Always reset to defaults | Always start fresh: all questions, random, all types/difficulties, show-after | ✓ |

**User's choice:** Always reset to defaults

### Save on launch

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — persist to config | Launching a quiz saves the chosen settings | |
| No — session-only | Settings are ephemeral, not persisted to config file | ✓ |

**User's choice:** Session-only — settings are NOT saved back to config

---

## Question Count Picker

| Option | Description | Selected |
|--------|-------------|----------|
| Slider only | CTkSlider from 1 to filtered count with live label | |
| Number entry only | Text field where student types a number | |
| Slider + number entry (bidirectional) | Both controls stay in sync — moving slider updates entry, typing updates slider | ✓ |
| Preset buttons | Buttons for 25%, 50%, 75%, All | |

**User's choice:** Slider + number entry, bidirectionally synced
**Notes:** Count is derived from `len(filtered_questions)` (actual items loaded), NOT from quiz metadata fields. Default is all questions (slider at max). The slider max updates live when type/difficulty filters change.

### Default count

| Option | Description | Selected |
|--------|-------------|----------|
| All questions | Slider at max | ✓ |
| Half the questions | Default to 50% | |
| Fixed number | Always start at fixed count | |

**User's choice:** All questions. User also clarified: question count should always come from the actual number of loaded items, not quiz metadata.

---

## Start Page Layout

### Visual structure

| Option | Description | Selected |
|--------|-------------|----------|
| Card-style header + settings below | Quiz name and question count in a header card at top, config options below, Start Quiz at bottom | ✓ |
| Two-column | Metadata left, config right | |
| Centered minimal | Quiz name centered, compact settings underneath | |

**User's choice:** Card-style header + settings below

### Last score display

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — show last score | Display the last result on the setup screen | |
| No — skip it | Keep the screen focused on configuration only | ✓ |

**User's choice:** No last score on setup screen

---

## Claude's Discretion

- Exact visual styling of the header card (colors, padding, typography)
- Whether count label shows "X questions" or "X of N questions"
- Error/disabled state when filtered count reaches 0

## Deferred Ideas

None — discussion stayed within phase scope.
