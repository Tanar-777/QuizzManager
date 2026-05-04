# Plan: QuizView Performance Rewrite

**Spec:** `docs/superpowers/specs/2026-05-01-quiz-view-performance-design.md`  
**Date:** 2026-05-01

---

## Task 1 — Rewrite MCQRenderer with plain tk inner widgets

**File:** `ui/renderers/mcq_renderer.py`

Replace CTk inner widgets with plain tk for speed. Keep `CTkFrame` only for the card
container and explanation block (needed for corner_radius / border_color).

**State changes:**
- Remove `_var: ctk.IntVar` — replace with `_selected: int = -1`
- Remove `_option_widgets: list[tuple]` — replace with `_option_rows: list[tuple[tk.Frame, tk.Label, tk.Label]]`
- Remove `restore_answer()` and `mark_answered()` — no longer needed

**Render method — complete rewrite of inner structure:**
```python
def render(self, parent, sq, on_answered=None):
    q = sq.question
    self._option_rows = []
    self._options = sq.shuffled_options
    self._correct_index = sq.correct_index
    self._on_answered = on_answered
    self._answered = False
    self._selected = -1

    diff_color = DIFF_COLORS.get(q.difficulty, TEXT_SECONDARY)

    card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=8,
                        border_width=2, border_color=diff_color)

    # Header (plain tk)
    header = tk.Frame(card, bg=BG_CARD)
    header.pack(fill="x", padx=14, pady=(12, 0))
    tk.Label(header, text=q.topic, fg=TEXT_SECONDARY, bg=BG_CARD,
             font=FONT_SMALL, anchor="w").pack(side="left")
    tk.Label(header, text=q.difficulty, fg=diff_color, bg=BG_CARD,
             font=(*FONT_SMALL[:2], "bold"), anchor="e").pack(side="right")

    # Question text (plain tk)
    tk.Label(card, text=q.question, fg=TEXT_PRIMARY, bg=BG_CARD,
             font=FONT_BODY, wraplength=580, justify="left",
             anchor="w").pack(anchor="w", padx=14, pady=(8, 10))

    # Option rows (plain tk, clickable)
    for i, opt in enumerate(sq.shuffled_options):
        row = tk.Frame(card, bg=BG_OPTION)
        row.pack(fill="x", padx=14, pady=2)
        indicator = tk.Label(row, text="○", bg=BG_OPTION, fg=TEXT_DIM,
                             font=FONT_SMALL, cursor="hand2")
        indicator.pack(side="left", padx=(8, 4), pady=6)
        text_lbl = tk.Label(row, text=opt, bg=BG_OPTION, fg=TEXT_OPTION,
                            font=FONT_OPTION, justify="left", anchor="w",
                            wraplength=520, cursor="hand2")
        text_lbl.pack(side="left", fill="x", expand=True, pady=6, padx=(0, 8))
        for w in (row, indicator, text_lbl):
            w.bind("<Button-1>", lambda e, i=i: self._handle_select(i))
        self._option_rows.append((row, indicator, text_lbl))

    # Explanation (hidden until correction, keep CTkFrame for styling)
    self._explanation_frame = ctk.CTkFrame(card, fg_color=BG_EXPLAIN, corner_radius=5)
    tk.Label(self._explanation_frame, text=f"💡 {q.explanation}",
             fg=TEXT_EXPLAIN, bg=BG_EXPLAIN, font=FONT_SMALL,
             wraplength=560, justify="left", anchor="w").pack(padx=10, pady=8, anchor="w")

    ctk.CTkFrame(card, fg_color="transparent", height=6).pack()
    return card
```

**get_answer():**
```python
def get_answer(self):
    return self._selected if self._selected >= 0 else None
```

**show_correction():**
```python
def show_correction(self, correct_index):
    chosen = self._selected
    for i, (row, indicator, text_lbl) in enumerate(self._option_rows):
        if i == correct_index:
            row.configure(bg=CORRECT_BG)
            indicator.configure(bg=CORRECT_BG, fg=CORRECT_TEXT, text="✓")
            text_lbl.configure(bg=CORRECT_BG, fg=CORRECT_TEXT,
                               text=f"✓ {self._options[i]}")
        elif i == chosen and chosen != correct_index:
            row.configure(bg=WRONG_BG)
            indicator.configure(bg=WRONG_BG, fg=WRONG_TEXT, text="✗")
            text_lbl.configure(bg=WRONG_BG, fg=WRONG_TEXT,
                               text=f"✗ {self._options[i]}")
        else:
            indicator.configure(fg=TEXT_DIM)
            text_lbl.configure(fg=TEXT_DIM)
    if self._explanation_frame:
        self._explanation_frame.pack(fill="x", padx=14, pady=(6, 6))
```

**_handle_select():**
```python
def _handle_select(self, idx):
    if self._answered:
        return
    self._selected = idx
    for i, (row, indicator, text_lbl) in enumerate(self._option_rows):
        if i == idx:
            indicator.configure(text="●", fg=ACCENT_RADIO)
            text_lbl.configure(fg=TEXT_PRIMARY)
        else:
            indicator.configure(text="○", fg=TEXT_DIM)
            text_lbl.configure(fg=TEXT_DIM)
    if self._on_answered is not None:
        self._answered = True
        self.show_correction(self._correct_index)
        self._on_answered(idx)
```

**Imports:** add `import tkinter as tk` at top. Remove unused CTk widget imports.

---

## Task 2 — Simplify OpenRenderer headers with plain tk labels

**File:** `ui/renderers/open_renderer.py`

Replace CTk header/label widgets with plain tk. Keep CTkTextbox and CTkButton.
Remove `restore_text()` and `mark_validated()`.

**In render():**
- Replace CTkFrame(header) → `tk.Frame(card, bg=BG_CARD)`
- Replace CTkLabel(topic) → `tk.Label(..., fg=TEXT_SECONDARY, bg=BG_CARD, font=FONT_SMALL)`
- Replace CTkLabel("Question ouverte") → `tk.Label(..., fg=diff_color, bg=BG_CARD, font=(*FONT_SMALL[:2], "bold"))`
- Replace CTkLabel(q.question) → `tk.Label(..., fg=TEXT_PRIMARY, bg=BG_CARD, font=FONT_BODY, wraplength=580, justify="left")`
- Keep CTkTextbox, CTkButton (Valider), explanation CTkFrames

**Remove methods:** `restore_text()`, `mark_validated()`, `_validated` field  
**Remove import:** `TEXT_DIM` if it becomes unused  
**Add import:** `import tkinter as tk`

---

## Task 3 — Rewrite QuizView (remove virtual scroll, add progress render)

**File:** `ui/quiz_view.py`

Complete removal of Canvas virtual scroll. Replace with CTkScrollableFrame + loading overlay.

### 3a. New state (replace all `_vs_*` and scroll state)

```python
# Progressive render
self._cards: list[tuple] = []      # (ShuffledQuestion, QuestionRenderer)
self._render_queue: list = []
self._render_job: Optional[str] = None
# UI refs set in _build()
self._scroll_frame = None
self._loading_frame = None
self._loading_label = None
self._progress_bar = None
```

Remove from __init__:
- `_vs_questions`, `_vs_widgets`, `_vs_heights`, `_vs_positions`
- `_corrections_shown`, `_open_texts`
- `_spawn_queue`, `_spawn_job`, `_overlay_ids`
- `_scroll_vel`, `_scroll_anim`
- Constants: `ESTIMATED_H`, `BUFFER_PX`, `GAP`, `_FRICTION`, `_SPEED`

### 3b. New _build()

```python
def _build(self):
    self.configure(fg_color=BG_APP)

    self._header_frame = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
    self._header_frame.pack(fill="x")

    self._warning_frame = ctk.CTkFrame(self, fg_color="#2d1f00", corner_radius=0)

    content = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
    content.pack(fill="both", expand=True)
    content.grid_columnconfigure(0, weight=1)
    content.grid_rowconfigure(0, weight=1)

    # Loading overlay (shown during render)
    self._loading_frame = tk.Frame(content, bg=BG_APP)
    self._loading_frame.grid(row=0, column=0, sticky="nsew")
    self._loading_label = ctk.CTkLabel(
        self._loading_frame,
        text="Sélectionne un quiz dans la barre latérale",
        text_color=TEXT_DIM, font=FONT_TITLE,
    )
    self._loading_label.pack(pady=(80, 14))
    self._progress_bar = ctk.CTkProgressBar(
        self._loading_frame, width=280, mode="determinate",
        progress_color=ACCENT,
    )
    self._progress_bar.set(0)
    # Not packed yet — revealed in show_loading()

    # Scroll frame (hidden until all cards rendered)
    self._scroll_frame = ctk.CTkScrollableFrame(content, fg_color=BG_APP)
    # Gridded in _on_all_rendered()

    self._footer = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
    self._footer.pack(fill="x")
```

### 3c. show_loading()

```python
def show_loading(self):
    if self._render_job is not None:
        self.after_cancel(self._render_job)
        self._render_job = None
    self._render_queue.clear()
    self._cards.clear()
    for w in self._scroll_frame.winfo_children():
        w.destroy()
    self._scroll_frame.grid_remove()
    self._loading_frame.grid(row=0, column=0, sticky="nsew")
    self._loading_label.configure(text="Chargement du quiz…")
    self._progress_bar.set(0)
    self._progress_bar.pack(pady=(0, 0))
```

### 3d. show_error()

```python
def show_error(self, message):
    self.show_loading()
    self._loading_label.configure(
        text=f"Erreur : {message}", text_color="#ef4444"
    )
    self._progress_bar.pack_forget()
```

### 3e. load_session()

```python
def load_session(self, session, last_score, correction_mode="final", issues=None):
    if self._render_job is not None:
        self.after_cancel(self._render_job)
        self._render_job = None
    self._session = session
    self._correction_mode = correction_mode
    self._pending_last_score = last_score
    self._cards.clear()
    self._render_queue.clear()

    self._rebuild_chrome()
    self._refresh_warnings(issues or [])
    self.show_loading()
    self._render_queue = list(session.questions)
    self._render_job = self.after(40, self._render_next_card)
```

### 3f. _render_next_card()

```python
def _render_next_card(self):
    self._render_job = None
    if not self._render_queue:
        self._on_all_rendered()
        return

    sq = self._render_queue.pop(0)
    total = len(self._session.questions)
    done = total - len(self._render_queue)
    self._progress_bar.set(done / total)
    self._loading_label.configure(
        text=f"Chargement… {done} / {total} questions"
    )

    renderer_cls = _RENDERER_MAP.get(sq.question.question_type, UnsupportedRenderer)
    renderer = renderer_cls()

    if self._correction_mode == "direct" and sq.question.question_type in ("mcq", "open"):
        def make_cb(sq_=sq):
            def on_answered(_chosen):
                if sq_.question.question_type == "mcq":
                    self._session.answers[sq_.question.id] = _chosen
                else:
                    self._session.answers[sq_.question.id] = -2
                self._maybe_finish_direct()
            return on_answered
        card = renderer.render(self._scroll_frame, sq, on_answered=make_cb())
    else:
        card = renderer.render(self._scroll_frame, sq)

    card.pack(fill="x", padx=12, pady=(0, 8))
    self._cards.append((sq, renderer))
    self._render_job = self.after(0, self._render_next_card)
```

### 3g. _on_all_rendered()

```python
def _on_all_rendered(self):
    self._loading_frame.grid_remove()
    self._scroll_frame.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=8)
```

### 3h. _do_correction()

```python
def _do_correction(self):
    results = []
    for sq, renderer in self._cards:
        q = sq.question
        if q.question_type == "mcq":
            chosen = renderer.get_answer()
            if chosen is not None:
                self._session.answers[q.id] = chosen
            chosen = self._session.answers.get(q.id)
            renderer.show_correction(sq.correct_index)
            is_correct = chosen is not None and chosen == sq.correct_index
            results.append({
                "id": q.id, "topic": q.topic,
                "correct": is_correct,
                "chosen": sq.shuffled_options[chosen] if chosen is not None else None,
                "expected": sq.shuffled_options[sq.correct_index],
            })
        elif q.question_type == "open":
            text = renderer.get_text_answer()
            renderer.show_correction()
            results.append({
                "id": q.id, "topic": q.topic,
                "correct": None,
                "chosen": text,
                "expected": q.options[0] if q.options else "",
            })
    self._show_score(results)
    self._on_save(results)
```

### 3i. _maybe_finish_direct()

```python
def _maybe_finish_direct(self):
    interactive_ids = {
        sq.question.id for sq, _ in self._cards
        if sq.question.question_type in ("mcq", "open")
    }
    if interactive_ids and interactive_ids.issubset(self._session.answers.keys()):
        self._do_correction()
```

### 3j. Remove methods

Delete entirely:
- `_vs_recalculate_positions()`
- `_vs_update_scrollregion()`
- `_vs_update_viewport()`
- `_ensure_spawn_running()`
- `_process_spawn_queue()`
- `_vs_spawn()`
- `_bind_scroll()`
- `_vs_recycle()`
- `_vs_resize_windows()`
- `_vs_reposition_all()`
- `_vs_clear()`
- `_deferred_load()`
- `_on_mousewheel()`
- `_scroll_tick()`
- `_on_yscroll()`
- `_on_canvas_configure()`
- `_clear_overlays()`
- `_show_placeholder()`
- `_show_loading_indicator()`

### 3k. Imports

Remove: `import tkinter as tk` for Canvas — actually keep `tk` since it's used for `tk.Frame` in loading overlay.  
Remove: unused `ctk.CTkScrollbar`, canvas-specific code.

---

## Task 4 — Smoke test

1. Launch app → sidebar appears
2. Select a quiz with 50+ questions → progress bar advances → quiz appears
3. Scroll through all questions → no missing cards
4. Select MCQ options → correct option highlights with ●
5. Click "Corriger" → green/red highlighting + explanations
6. Select a quiz with open questions → type answer → Corriger → expected answer shown
7. Verify score display in footer

---

## Files Modified

| File | Change |
|------|--------|
| `ui/renderers/mcq_renderer.py` | Rewrite inner widgets with plain tk |
| `ui/renderers/open_renderer.py` | Replace header CTkLabels with tk.Label, remove restore/mark methods |
| `ui/quiz_view.py` | Remove virtual scroll, add CTkScrollableFrame + progress bar loading |
