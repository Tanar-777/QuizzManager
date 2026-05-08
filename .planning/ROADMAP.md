# Roadmap: QuizManager

## Overview

This milestone replaces the immediate-launch quiz flow with a proper setup experience. A dedicated start page lets students configure their session before beginning. Once configuration is complete, the sidebar's now-redundant filter controls are removed. The milestone closes with a post-quiz recap screen that replaces the minimal existing results view, giving students a clear breakdown of what they got right and wrong.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Quiz Start Page + Configuration** - Replace immediate quiz launch with a setup screen containing all session configuration options
- [ ] **Phase 2: Sidebar Cleanup** - Remove filter controls from sidebar now that configuration lives on the start page
- [ ] **Phase 3: Post-Quiz Recap** - Replace the minimal results view with a full recap screen showing score breakdown and wrong answer review

## Phase Details

### Phase 1: Quiz Start Page + Configuration
**Goal**: Students can configure a quiz session before it starts, instead of the quiz launching immediately on sidebar click
**Depends on**: Nothing (first phase)
**Requirements**: QSTART-01, QSTART-02, QSTART-03, QCFG-01, QCFG-02, QCFG-03, QCFG-04, QCFG-05
**Success Criteria** (what must be TRUE):
  1. Clicking a quiz template in the sidebar opens a setup screen instead of immediately starting the quiz
  2. The setup screen shows the quiz name and total number of available questions
  3. User can set the number of questions to draw (e.g., 20 of 50), choose random or ordered sequence, filter by question type, filter by difficulty, and choose when corrections are shown
  4. Clicking "Start Quiz" on the setup screen launches the session with the chosen options applied
**Plans**: TBD
**UI hint**: yes

### Phase 2: Sidebar Cleanup
**Goal**: The sidebar contains only course/quiz navigation — all filter and mode controls have been removed
**Depends on**: Phase 1
**Requirements**: SBAR-01, SBAR-02, SBAR-03
**Success Criteria** (what must be TRUE):
  1. The sidebar shows no difficulty filter checkboxes
  2. The sidebar shows no question type filter checkboxes
  3. The sidebar shows no correction mode or randomize toggles
  4. Course and quiz navigation in the sidebar works exactly as before
**Plans**: TBD
**UI hint**: yes

### Phase 3: Post-Quiz Recap
**Goal**: After submitting a quiz, students see a meaningful results screen instead of the minimal existing view
**Depends on**: Phase 1
**Requirements**: RECAP-01, RECAP-02, RECAP-03, RECAP-04, RECAP-05, RECAP-06
**Success Criteria** (what must be TRUE):
  1. Submitting a quiz replaces the quiz view with a recap screen (no modal overlay)
  2. Recap shows overall score as a correct count and percentage
  3. Recap shows score broken down by question type and by difficulty level
  4. Recap lists every incorrectly answered question with the correct answer displayed
  5. Student can return to the quiz browser or retake the same quiz with the same configuration from the recap screen
**Plans**: TBD
**UI hint**: yes

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Quiz Start Page + Configuration | 0/TBD | Not started | - |
| 2. Sidebar Cleanup | 0/TBD | Not started | - |
| 3. Post-Quiz Recap | 0/TBD | Not started | - |
