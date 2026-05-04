# QuizView Performance Redesign

**Date:** 2026-05-01  
**Status:** Approved

## Problem

`QuizView` used a Canvas-based virtual scroll to handle large quizzes (100+ questions). This caused three issues:

1. **Questions disappearing** — `CTkScrollableFrame` scrollregion doesn't update correctly when widgets are added asynchronously to a visible frame. Virtual scroll partially worked around this but introduced state-management complexity.
2. **Slow initial load** — Each visible card spawned ~17 CTkWidgets × ~3ms each = ~50ms/card. As the user scrolled, new cards appeared with a noticeable pop-in lag.
3. **Ugly fast scroll** — Virtual scroll + custom Canvas scroll felt unnatural and had jank at boundaries.

## Solution

**All-at-once render into a hidden frame, reveal when done.**

- Render all cards progressively into a `CTkScrollableFrame` that is hidden during loading.
- Show a determinate progress bar ("N/total questions") while rendering.
- When the last card is done, hide the loading overlay and reveal the scroll frame.
- This eliminates the scrollregion bug (frame is only shown after all widgets exist), the pop-in lag (no virtual scroll recycling), and the scroll jank (CTkScrollableFrame uses native Tk scroll).

**Mixed widget approach for speed.**

- MCQ card outer container: `CTkFrame` (needed for corner_radius + border_color).
- MCQ card inner content: plain `tk` widgets (`tk.Frame`, `tk.Label`) instead of CTk equivalents.
- CTk widgets cost ~3ms each; plain tk widgets cost ~0.3ms. Each MCQ card goes from ~50ms to ~5–8ms.
- Result: 100 cards × 6ms ≈ 600ms total render time, shown progressively with a progress bar.

## Architecture

### QuizView

```
QuizView (CTkFrame)
├── _header_frame (CTkFrame)
├── _warning_frame (CTkFrame, conditional)
├── _content (CTkFrame, fill+expand)
│   ├── _loading_frame (tk.Frame, shown during load)
│   │   ├── _loading_label (CTkLabel)
│   │   └── _progress_bar (CTkProgressBar, mode=determinate)
│   └── _scroll_frame (CTkScrollableFrame, shown when done)
│       └── card × N (packed with padx=12, pady=(0,8))
└── _footer (CTkFrame)
```

State:
- `_cards: list[tuple[ShuffledQuestion, QuestionRenderer]]` — all rendered cards
- `_render_queue: list[ShuffledQuestion]` — remaining to render
- `_render_job: Optional[str]` — pending after() id
- `_session.answers: dict` — MCQ answer storage (unchanged)

Removed state (no more virtual scroll):
- `_vs_questions`, `_vs_widgets`, `_vs_heights`, `_vs_positions`
- `_corrections_shown`, `_open_texts`, `_spawn_queue`, `_spawn_job`, `_overlay_ids`
- `_scroll_vel`, `_scroll_anim`

### MCQRenderer

Replaces CTk widgets with plain tk equivalents for inner content:

| Before | After | Speedup |
|--------|-------|---------|
| CTkFrame (header) | tk.Frame | 10× |
| CTkLabel × 3 | tk.Label × 3 | 10× |
| CTkFrame × 4 (option rows) | tk.Frame × 4 | 10× |
| CTkRadioButton × 4 | tk.Label × 4 (click bound) | 10× |
| CTkFrame (explanation) | Keep CTkFrame | — |

Click selection: each option row (`tk.Frame` + `tk.Label`) has `<Button-1>` binding. State tracked in `self._selected: int`. Visual feedback: indicator character changes `○` → `●` on select, `✓`/`✗` on correction.

### OpenRenderer

Similar treatment for labels. CTkTextbox and CTkButton kept (no good plain-tk alternative for text input).

## Removed Features

- Virtual scroll (Canvas + recycling) — no longer needed
- `restore_answer()`, `mark_answered()` on MCQRenderer — recycling no longer happens
- `restore_text()`, `mark_validated()` on OpenRenderer — recycling no longer happens
- Custom mousewheel smooth scroll — CTkScrollableFrame handles scroll natively

## Acceptance Criteria

1. Opening a 100+ question quiz shows a progress bar that advances from 0% to 100%.
2. The quiz is fully scrollable after load with no missing questions.
3. Scrolling is smooth (no custom jank from previous Canvas implementation).
4. MCQ selection works: click an option → it highlights; Corriger → green/red/explanation.
5. Open questions work: type answer → Corriger → expected answer + explanation shown.
6. Direct mode works: answer each question → quiz auto-corrects when all done.
7. Score is computed and saved correctly.
