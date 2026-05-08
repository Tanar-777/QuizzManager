# Requirements: QuizManager

**Defined:** 2026-05-08
**Core Value:** A student can open any quiz template, configure exactly how they want to practice it, take the quiz, and immediately understand what they got wrong — all without leaving the app.

## v1 Requirements

### Quiz Start Page

- [ ] **QSTART-01**: When user clicks a quiz template in the sidebar, a dedicated setup screen opens instead of immediately starting the quiz
- [ ] **QSTART-02**: Setup screen displays the quiz name and total number of questions available
- [ ] **QSTART-03**: Setup screen has a "Start Quiz" button that launches the session with the selected options

### Quiz Configuration

- [ ] **QCFG-01**: User can set how many questions to include (X of N) from the total available
- [ ] **QCFG-02**: User can choose between random order and original file order
- [ ] **QCFG-03**: User can filter questions by type (MCQ only, open-ended only, or all)
- [ ] **QCFG-04**: User can filter questions by difficulty (any combination of easy / medium / hard)
- [ ] **QCFG-05**: User can choose whether answer corrections are shown immediately per question or only in the final recap

### Sidebar Cleanup

- [ ] **SBAR-01**: Difficulty filter controls are removed from the sidebar
- [ ] **SBAR-02**: Question type filter controls are removed from the sidebar
- [ ] **SBAR-03**: Correction mode and randomize toggles are removed from the sidebar

### Post-Quiz Recap

- [ ] **RECAP-01**: After submitting a quiz, a results screen replaces the quiz view
- [ ] **RECAP-02**: Results screen shows overall score (correct count and percentage)
- [ ] **RECAP-03**: Results screen shows score breakdown by question type
- [ ] **RECAP-04**: Results screen shows score breakdown by difficulty level
- [ ] **RECAP-05**: Results screen lists each incorrectly answered question with the correct answer shown
- [ ] **RECAP-06**: Results screen lets user return to quiz browser or retake with the same config

## v2 Requirements

### Progress Tracking

- **PROG-01**: User can view performance history across multiple attempts on the same quiz
- **PROG-02**: User can see improvement trends over time per quiz

### Advanced Filtering

- **FILT-01**: User can filter questions by topic/tag on the setup screen
- **FILT-02**: User can filter questions by Bloom's level on the setup screen

### Quiz Timer

- **TIMER-01**: User can set a time limit per question or for the full quiz on the setup screen

### Full Review

- **REVIEW-01**: After quiz, user can view all questions (not just wrong ones) with their answers vs correct answers

## Out of Scope

| Feature | Reason |
|---------|--------|
| Export or share results | Not requested for this milestone |
| Mobile app | Desktop-only (customtkinter) |
| Cloud sync / multi-device | No server infrastructure |
| User accounts / login | Local desktop app, single user |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| QSTART-01 | Phase 1 | Pending |
| QSTART-02 | Phase 1 | Pending |
| QSTART-03 | Phase 1 | Pending |
| QCFG-01 | Phase 1 | Pending |
| QCFG-02 | Phase 1 | Pending |
| QCFG-03 | Phase 1 | Pending |
| QCFG-04 | Phase 1 | Pending |
| QCFG-05 | Phase 1 | Pending |
| SBAR-01 | Phase 2 | Pending |
| SBAR-02 | Phase 2 | Pending |
| SBAR-03 | Phase 2 | Pending |
| RECAP-01 | Phase 3 | Pending |
| RECAP-02 | Phase 3 | Pending |
| RECAP-03 | Phase 3 | Pending |
| RECAP-04 | Phase 3 | Pending |
| RECAP-05 | Phase 3 | Pending |
| RECAP-06 | Phase 3 | Pending |

**Coverage:**
- v1 requirements: 17 total
- Mapped to phases: 17
- Unmapped: 0 ✓

---
*Requirements defined: 2026-05-08*
*Last updated: 2026-05-08 after roadmap creation — all requirements mapped*
