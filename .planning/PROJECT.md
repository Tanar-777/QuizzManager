# QuizManager

## What This Is

A Python desktop application (customtkinter) for exam preparation. Students load quiz templates from their course directories, configure and run quiz sessions, and review their results. The app also includes LLM-powered tools for question generation, note synthesis, and a notes chat feature.

## Core Value

A student can open any quiz template, configure exactly how they want to practice it, take the quiz, and immediately understand what they got wrong — all without leaving the app.

## Requirements

### Validated

- ✓ Load quiz templates from JSON files in course directories — existing
- ✓ Run quiz sessions with MCQ and open-ended question types — existing
- ✓ Filter questions by difficulty and type (sidebar controls) — existing
- ✓ Show/hide answer corrections during quiz — existing
- ✓ Randomize or keep ordered question sequence — existing
- ✓ Save session results to JSON response files — existing
- ✓ LLM question generation from course notes — existing
- ✓ PDF extraction for course material import — existing
- ✓ Notes view with LLM chat — existing
- ✓ Theme system (light/dark) — existing

### Active

- [ ] **Quiz start page** — When clicking a quiz template in the sidebar, show a dedicated setup screen (quiz name, question count, configurable options) before launching the quiz
- [ ] **Full config on start page** — Start page controls: select X of N questions, random vs ordered, filter by question type, filter by difficulty, show answers during vs after quiz
- [ ] **Remove sidebar filter controls** — Sidebar parameter panel removed; all config moves to start page
- [ ] **Post-quiz recap view** — After quiz submission, replace quiz view with a results screen showing overall score and performance breakdown
- [ ] **Recap statistics** — Score broken down by question type and difficulty level
- [ ] **Wrong answers review** — Recap lists each incorrectly answered question with the correct answer shown

### Out of Scope

- Historical progress tracking (compare attempts over time) — deferred to future milestone
- Timer per question or total quiz timer — not requested for this milestone
- Filter by topic/tag — not in scope for this milestone
- Export or share results — not requested

## Context

**Existing architecture:** MVC with `core/` (business logic) and `ui/` (customtkinter views). Quiz flow: sidebar click → `AppWindow._on_quiz_selected` → `FileManager.load_quiz` (background thread) → `QuizEngine.prepare` → `QuizView.load_session`.

**Current quiz start behavior:** Clicking a template in the sidebar immediately loads and renders the quiz. No intermediate screen.

**Sidebar currently contains:** Course/quiz navigation tree + parameter controls (difficulty filter checkboxes, question type filter checkboxes, randomize toggle, correction mode toggle). The parameter controls are being replaced by the start page.

**Existing results infrastructure:** `QuizEngine.evaluate(session)` already computes results. `FileManager` saves results to JSON. QuizView has a `show_results()` method but it's minimal.

**Question model fields relevant to recap:** `question_type`, `difficulty`, `bloom_level`, `topic` — all available for breakdown statistics.

## Constraints

- **Tech stack:** Python + customtkinter — no new UI framework
- **Architecture:** New views follow existing MVC pattern; no new core business logic paradigm
- **Data:** No database — all state in memory during session, persisted to JSON files

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Start page replaces sidebar params | Single place for configuration; cleaner flow | — Pending |
| Recap replaces quiz view (not overlay) | Cleaner navigation; modal overlays are awkward in CTk | — Pending |
| Recap shows wrong answers only (not full review) | Enough signal without overwhelming; full review deferred | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-05-08 after initialization*
