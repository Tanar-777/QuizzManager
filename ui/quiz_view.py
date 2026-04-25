from __future__ import annotations

import tkinter as tk
from pathlib import Path
from typing import Callable, Optional

import customtkinter as ctk

from core.models import Session
from core.quiz_validator import ValidationIssue
from ui.renderers.mcq_renderer import MCQRenderer
from ui.renderers.open_renderer import OpenRenderer
from ui.renderers.unsupported_renderer import UnsupportedRenderer
from ui.theme import (
    BG_APP, BG_HEADER, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_SCORE,
    ACCENT, ACCENT_HOVER,
    FONT_TITLE, FONT_META, FONT_BUTTON, FONT_SMALL,
)

_RENDERER_MAP = {
    "mcq": MCQRenderer,
    "open": OpenRenderer,
}


class QuizView(ctk.CTkFrame):
    ESTIMATED_H = 280
    BUFFER_PX = 600
    GAP = 8
    _FRICTION = 0.78
    _SPEED = 0.04

    def __init__(self, parent, on_save: Callable, **kwargs):
        super().__init__(parent, **kwargs)
        self._on_save = on_save
        self._session: Optional[Session] = None
        self._correction_mode: str = "final"
        self._pending_last_score: Optional[tuple] = None
        self._pending_render: Optional[str] = None

        # Virtual scroll state
        self._vs_questions: list = []
        self._vs_widgets: dict[int, tuple] = {}   # idx → (container, win_id, renderer)
        self._vs_heights: dict[int, int] = {}
        self._vs_positions: list[int] = []
        self._corrections_shown: set = set()       # question IDs where correction visible
        self._open_texts: dict[str, str] = {}      # open question ID → saved text
        self._spawn_queue: list[int] = []
        self._spawn_job: Optional[str] = None
        self._overlay_ids: list[int] = []          # canvas item IDs for non-question overlays

        # Smooth scroll
        self._scroll_vel: float = 0.0
        self._scroll_anim: bool = False

        self._build()

    # ── Public API ─────────────────────────────────────────────────────────────

    def show_loading(self) -> None:
        """Show spinner immediately — call before async quiz data fetch."""
        if self._pending_render is not None:
            self.after_cancel(self._pending_render)
            self._pending_render = None
        self._show_loading_indicator()

    def show_error(self, message: str) -> None:
        self._show_loading_indicator()   # clears existing content
        self._clear_overlays()
        lbl = ctk.CTkLabel(
            self._canvas, text=f"Erreur : {message}",
            text_color="#ef4444", font=FONT_TITLE,
        )
        win_id = self._canvas.create_window(20, 60, anchor="nw", window=lbl)
        self._overlay_ids.append(win_id)

    def load_session(
        self,
        session: Session,
        last_score: Optional[tuple[int, int]],
        correction_mode: str = "final",
        issues: Optional[list[ValidationIssue]] = None,
    ) -> None:
        if self._pending_render is not None:
            self.after_cancel(self._pending_render)
            self._pending_render = None

        self._session = session
        self._correction_mode = correction_mode
        self._pending_last_score = last_score
        self._corrections_shown = set()
        self._open_texts = {}

        self._rebuild_chrome()
        self._refresh_warnings(issues or [])
        self._show_loading_indicator()
        self._pending_render = self.after(40, self._deferred_load)

    # ── Build ──────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.configure(fg_color=BG_APP)

        self._header_frame = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        self._header_frame.pack(fill="x")

        self._warning_frame = ctk.CTkFrame(self, fg_color="#2d1f00", corner_radius=0)

        content = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        content.pack(fill="both", expand=True)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(0, weight=1)

        self._canvas = tk.Canvas(content, bg=BG_APP, highlightthickness=0)
        self._canvas.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=8)

        self._scrollbar = ctk.CTkScrollbar(content, orientation="vertical")
        self._scrollbar.grid(row=0, column=1, sticky="ns", pady=8)

        self._canvas.configure(yscrollcommand=self._on_yscroll)
        self._scrollbar.configure(command=self._canvas.yview)
        self._canvas.bind("<MouseWheel>", self._on_mousewheel)
        self._canvas.bind("<Configure>", self._on_canvas_configure)

        self._footer = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        self._footer.pack(fill="x")

        self._show_placeholder()

    # ── Smooth scroll ──────────────────────────────────────────────────────────

    def _on_mousewheel(self, event: tk.Event) -> None:
        self._scroll_vel += int(-1 * (event.delta / 120)) * self._SPEED
        if not self._scroll_anim:
            self._scroll_anim = True
            self._scroll_tick()

    def _scroll_tick(self) -> None:
        if abs(self._scroll_vel) < 0.0003:
            self._scroll_vel = 0.0
            self._scroll_anim = False
            return
        top = self._canvas.yview()[0]
        self._canvas.yview_moveto(max(0.0, min(1.0, top + self._scroll_vel)))
        self._scroll_vel *= self._FRICTION
        self.after(16, self._scroll_tick)

    def _on_yscroll(self, *args) -> None:
        self._scrollbar.set(*args)
        self._vs_update_viewport()

    def _on_canvas_configure(self, event: tk.Event) -> None:
        self._vs_update_scrollregion()
        self._vs_resize_windows()
        self._vs_update_viewport()

    # ── Chrome (header + footer) ──────────────────────────────────────────────

    def _rebuild_chrome(self) -> None:
        for w in self._header_frame.winfo_children():
            w.destroy()
        for w in self._footer.winfo_children():
            w.destroy()

        session = self._session
        left = ctk.CTkFrame(self._header_frame, fg_color="transparent")
        left.pack(side="left", padx=14, pady=10)
        ctk.CTkLabel(
            left, text=Path(session.quiz_path).stem,
            text_color=TEXT_PRIMARY, font=FONT_TITLE,
        ).pack(anchor="w")
        meta = session.quiz_meta
        meta_text = (
            f"{meta.get('question_count', len(session.questions))} questions"
            f" · {meta.get('difficulty', '')}"
            f" · {meta.get('generated', '')}"
        )
        ctk.CTkLabel(left, text=meta_text, text_color=TEXT_SECONDARY, font=FONT_SMALL).pack(anchor="w")

        if self._pending_last_score:
            right = ctk.CTkFrame(self._header_frame, fg_color="transparent")
            right.pack(side="right", padx=14, pady=10)
            ctk.CTkLabel(
                right,
                text=f"Dernier score : {self._pending_last_score[0]} / {self._pending_last_score[1]}",
                text_color=TEXT_SCORE, font=FONT_META,
            ).pack()

        btn_label = "Terminer →" if self._correction_mode == "direct" else "Corriger →"
        self._correct_btn = ctk.CTkButton(
            self._footer,
            text=btn_label,
            font=FONT_BUTTON,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            command=self._do_correction,
        )
        self._correct_btn.pack(side="right", padx=14, pady=10)

    # ── Warning banner ─────────────────────────────────────────────────────────

    def _refresh_warnings(self, issues: list[ValidationIssue]) -> None:
        for w in self._warning_frame.winfo_children():
            w.destroy()

        if not issues:
            self._warning_frame.pack_forget()
            return

        errors = [i for i in issues if i.level == "error"]
        warnings = [i for i in issues if i.level == "warning"]
        self._warning_frame.pack(fill="x", after=self._header_frame)

        inner = ctk.CTkFrame(self._warning_frame, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=6)

        summary = []
        if errors:
            summary.append(f"🔴 {len(errors)} erreur(s)")
        if warnings:
            summary.append(f"🟡 {len(warnings)} avertissement(s)")

        ctk.CTkLabel(
            inner,
            text="Problèmes détectés dans ce quiz — vérifier la console : " + "  ".join(summary),
            text_color="#fcd34d", font=FONT_SMALL, anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            inner, text="✕", width=28, height=24,
            fg_color="transparent", hover_color="#3d2800",
            text_color="#fcd34d", font=FONT_SMALL,
            command=self._warning_frame.pack_forget,
        ).pack(side="right")

    # ── Overlays (loading, placeholder, error) ─────────────────────────────────

    def _clear_overlays(self) -> None:
        for item_id in self._overlay_ids:
            try:
                self._canvas.delete(item_id)
            except Exception:
                pass
        self._overlay_ids.clear()

    def _show_placeholder(self) -> None:
        self._clear_overlays()
        lbl = ctk.CTkLabel(
            self._canvas,
            text="Sélectionne un quiz dans la barre latérale",
            text_color=TEXT_DIM, font=FONT_TITLE,
        )
        win_id = self._canvas.create_window(20, 60, anchor="nw", window=lbl)
        self._overlay_ids.append(win_id)

    def _show_loading_indicator(self) -> None:
        self._vs_clear()
        self._clear_overlays()
        self._canvas.configure(scrollregion=(0, 0, 0, 0))

        frame = tk.Frame(self._canvas, bg=BG_APP)
        lbl = ctk.CTkLabel(
            frame, text="Chargement du quiz…",
            text_color=TEXT_SECONDARY, font=FONT_TITLE,
        )
        lbl.pack(pady=(0, 14))
        bar = ctk.CTkProgressBar(frame, width=220, mode="indeterminate", progress_color=ACCENT)
        bar.pack()
        bar.start()

        win_id = self._canvas.create_window(20, 60, anchor="nw", window=frame)
        self._overlay_ids.append(win_id)
        self.update_idletasks()

    # ── Virtual scroll infrastructure ──────────────────────────────────────────

    def _vs_recalculate_positions(self) -> None:
        pos = [0]
        for i in range(len(self._vs_questions)):
            h = self._vs_heights.get(i, self.ESTIMATED_H)
            pos.append(pos[-1] + h + self.GAP)
        self._vs_positions = pos

    def _vs_update_scrollregion(self) -> None:
        total_h = self._vs_positions[-1] if len(self._vs_positions) > 1 else 0
        w = self._canvas.winfo_width()
        self._canvas.configure(scrollregion=(0, 0, w, total_h + 20))

    def _vs_update_viewport(self) -> None:
        if not self._vs_questions or not self._vs_positions:
            return
        y1, y2 = self._canvas.yview()
        total = self._vs_positions[-1] if len(self._vs_positions) > 1 else 1
        top_px = y1 * total
        bot_px = y2 * total

        needed: set[int] = set()
        for i in range(len(self._vs_questions)):
            s_top = self._vs_positions[i]
            s_bot = (self._vs_positions[i + 1]
                     if i + 1 < len(self._vs_positions)
                     else s_top + self.ESTIMATED_H)
            if s_bot > top_px - self.BUFFER_PX and s_top < bot_px + self.BUFFER_PX:
                needed.add(i)

        for idx in list(self._vs_widgets.keys()):
            if idx not in needed:
                self._vs_recycle(idx)

        to_spawn = sorted(idx for idx in needed if idx not in self._vs_widgets)
        if to_spawn:
            self._spawn_queue = to_spawn
            self._ensure_spawn_running()

    def _ensure_spawn_running(self) -> None:
        if self._spawn_job is None and self._spawn_queue:
            self._spawn_job = self.after(0, self._process_spawn_queue)

    def _process_spawn_queue(self) -> None:
        self._spawn_job = None
        if not self._spawn_queue:
            return
        idx = self._spawn_queue.pop(0)
        if idx not in self._vs_widgets and idx < len(self._vs_questions):
            self._vs_spawn(idx)
        if self._spawn_queue:
            self._spawn_job = self.after(0, self._process_spawn_queue)

    def _vs_spawn(self, idx: int) -> None:
        sq = self._vs_questions[idx]
        renderer_cls = _RENDERER_MAP.get(sq.question.question_type, UnsupportedRenderer)
        renderer = renderer_cls()

        container = tk.Frame(self._canvas, bg=BG_APP)

        is_interactive = sq.question.question_type in ("mcq", "open")
        if self._correction_mode == "direct" and is_interactive:
            def make_callback(sq_=sq):
                def on_answered(_chosen):
                    if sq_.question.question_type == "mcq":
                        self._session.answers[sq_.question.id] = _chosen
                    else:
                        self._session.answers[sq_.question.id] = -2
                    self._corrections_shown.add(sq_.question.id)
                    self._maybe_finish_direct()
                return on_answered
            card = renderer.render(container, sq, on_answered=make_callback())
        else:
            card = renderer.render(container, sq)

        card.pack(fill="x")

        # Restore saved state
        qid = sq.question.id
        if sq.question.question_type == "mcq":
            saved = self._session.answers.get(qid)
            if saved is not None and saved >= 0:
                renderer.restore_answer(saved)
                renderer.mark_answered()
        elif sq.question.question_type == "open":
            saved_text = self._open_texts.get(qid, "")
            if saved_text:
                renderer.restore_text(saved_text)
            if qid in self._session.answers:
                renderer.mark_validated()

        if qid in self._corrections_shown:
            renderer.show_correction(sq.correct_index)

        # Bind mousewheel on all children so scrolling works over cards
        self._bind_scroll(container)

        y_pos = self._vs_positions[idx]
        canvas_w = max(self._canvas.winfo_width() - 8, 10)
        win_id = self._canvas.create_window(4, y_pos, anchor="nw", window=container, width=canvas_w)
        self._vs_widgets[idx] = (container, win_id, renderer)

        def _on_configure(event, i=idx):
            container.unbind("<Configure>")
            actual_h = event.height
            if actual_h > 10 and actual_h != self._vs_heights.get(i, 0):
                self._vs_heights[i] = actual_h
                self._vs_recalculate_positions()
                self._vs_update_scrollregion()
                self._vs_reposition_all()
                self.after(0, self._vs_update_viewport)
        container.bind("<Configure>", _on_configure)

    def _bind_scroll(self, widget: tk.Widget) -> None:
        widget.bind("<MouseWheel>", self._on_mousewheel, add="+")
        for child in widget.winfo_children():
            self._bind_scroll(child)

    def _vs_recycle(self, idx: int) -> None:
        if idx not in self._vs_widgets:
            return
        container, win_id, renderer = self._vs_widgets[idx]
        sq = self._vs_questions[idx]

        # Save volatile state before destroying widget
        if sq.question.question_type == "mcq" and self._correction_mode == "final":
            answer = renderer.get_answer()
            if answer is not None:
                self._session.answers[sq.question.id] = answer
        elif sq.question.question_type == "open":
            text = renderer.get_text_answer()
            if text:
                self._open_texts[sq.question.id] = text

        self._canvas.delete(win_id)
        container.destroy()
        del self._vs_widgets[idx]

    def _vs_resize_windows(self) -> None:
        canvas_w = max(self._canvas.winfo_width() - 8, 10)
        for idx, (container, win_id, renderer) in self._vs_widgets.items():
            self._canvas.itemconfigure(win_id, width=canvas_w)

    def _vs_reposition_all(self) -> None:
        for idx, (container, win_id, renderer) in self._vs_widgets.items():
            self._canvas.coords(win_id, 4, self._vs_positions[idx])

    def _vs_clear(self) -> None:
        if self._spawn_job:
            self.after_cancel(self._spawn_job)
            self._spawn_job = None
        self._spawn_queue.clear()
        for idx in list(self._vs_widgets.keys()):
            container, win_id, renderer = self._vs_widgets[idx]
            self._canvas.delete(win_id)
            container.destroy()
        self._vs_widgets.clear()
        self._vs_questions = []
        self._vs_heights = {}
        self._vs_positions = []

    # ── Deferred quiz setup ────────────────────────────────────────────────────

    def _deferred_load(self) -> None:
        self._pending_render = None
        self._clear_overlays()
        self._vs_questions = list(self._session.questions)
        self._vs_heights = {i: self.ESTIMATED_H for i in range(len(self._vs_questions))}
        self._vs_recalculate_positions()
        self._vs_update_scrollregion()
        self.after(0, self._vs_update_viewport)

    # ── Correction ─────────────────────────────────────────────────────────────

    def _do_correction(self) -> None:
        # Capture answers + text from currently-visible renderers before they may be recycled
        for idx, (container, win_id, renderer) in self._vs_widgets.items():
            sq = self._vs_questions[idx]
            if sq.question.question_type == "mcq":
                answer = renderer.get_answer()
                if answer is not None:
                    self._session.answers[sq.question.id] = answer
            elif sq.question.question_type == "open":
                text = renderer.get_text_answer()
                if text:
                    self._open_texts[sq.question.id] = text

        # Mark all corrections as shown; show on currently-rendered cards
        self._corrections_shown.update(sq.question.id for sq in self._vs_questions)
        for idx, (container, win_id, renderer) in self._vs_widgets.items():
            sq = self._vs_questions[idx]
            if sq.question.question_type in ("mcq", "open"):
                renderer.show_correction(sq.correct_index)

        # Build results from stored answers (works for recycled cards too)
        results = []
        for sq in self._vs_questions:
            q = sq.question
            if q.question_type == "mcq":
                chosen = self._session.answers.get(q.id)
                is_correct = chosen is not None and chosen == sq.correct_index
                results.append({
                    "id": q.id,
                    "topic": q.topic,
                    "correct": is_correct,
                    "chosen": sq.shuffled_options[chosen] if chosen is not None else None,
                    "expected": sq.shuffled_options[sq.correct_index],
                })
            elif q.question_type == "open":
                text = self._open_texts.get(q.id, "")
                results.append({
                    "id": q.id,
                    "topic": q.topic,
                    "correct": None,
                    "chosen": text,
                    "expected": q.options[0] if q.options else "",
                })

        self._show_score(results)
        self._on_save(results)

    def _maybe_finish_direct(self) -> None:
        interactive_ids = {
            sq.question.id for sq in self._vs_questions
            if sq.question.question_type in ("mcq", "open")
        }
        if interactive_ids and interactive_ids.issubset(self._session.answers.keys()):
            self._do_correction()

    def _show_score(self, results: list[dict]) -> None:
        mcq_results = [r for r in results if r["correct"] is not None]
        open_results = [r for r in results if r["correct"] is None]

        score = sum(1 for r in mcq_results if r["correct"])
        total = len(mcq_results)
        pct = round(score / total * 100) if total else 0

        self._correct_btn.configure(
            state="disabled",
            text="Terminé" if self._correction_mode == "direct" else "Corrigé",
        )

        score_text = f"Score : {score} / {total}  ({pct}%)"
        if open_results:
            score_text += f"  +  {len(open_results)} ouverte(s) à évaluer"

        ctk.CTkLabel(
            self._footer,
            text=score_text,
            text_color=TEXT_SCORE, font=FONT_BUTTON,
        ).pack(side="left", padx=14, pady=10)
