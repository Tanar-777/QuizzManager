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
    "mcq":  MCQRenderer,
    "open": OpenRenderer,
}


class SmoothScrollableFrame(ctk.CTkScrollableFrame):
    """CTkScrollableFrame with momentum-based smooth scrolling.

    Patches canvas.yview_scroll so CTk's own MouseWheel binding triggers
    our animation instead of an instant jump — no bind_all interference.
    """
    _FRICTION = 0.78
    _SPEED    = 0.04

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._vel = 0.0
        self._animating = False
        _orig = self._parent_canvas.yview_scroll

        def _smooth(number, what):
            if what == "units":
                self._vel += number * self._SPEED
                if not self._animating:
                    self._animating = True
                    self._tick()
            else:
                _orig(number, what)

        self._parent_canvas.yview_scroll = _smooth

    def _tick(self):
        if abs(self._vel) < 0.0003:
            self._vel = 0.0
            self._animating = False
            return
        top = self._parent_canvas.yview()[0]
        self._parent_canvas.yview_moveto(max(0.0, min(1.0, top + self._vel)))
        self._vel *= self._FRICTION
        self._parent_canvas.after(16, self._tick)


class QuizView(ctk.CTkFrame):
    def __init__(self, parent, on_save: Callable, **kwargs):
        super().__init__(parent, **kwargs)
        self._on_save = on_save
        self._renderers: list[tuple] = []
        self._session: Optional[Session] = None
        self._correction_mode: str = "final"
        self._pending_render: Optional[str] = None
        self._pending_last_score: Optional[tuple] = None
        self._render_queue: list = []
        self._render_job: Optional[str] = None
        self._render_gen: int = 0
        self._build()

    # ── Public API ────────────────────────────────────────────────────────────

    def show_loading(self) -> None:
        """Show indeterminate loading state (called before async data fetch)."""
        if self._render_job is not None:
            self.after_cancel(self._render_job)
            self._render_job = None
        if self._pending_render is not None:
            self.after_cancel(self._pending_render)
            self._pending_render = None
        self._render_queue.clear()
        self._render_gen += 1
        self._show_loading()

    def show_error(self, message: str) -> None:
        """Show error state after a failed async load."""
        for w in self._scroll.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self._scroll,
            text=f"Erreur : {message}",
            text_color="#ef4444", font=FONT_TITLE,
        ).pack(expand=True, pady=60)

    def load_session(
        self,
        session: Session,
        last_score: Optional[tuple[int, int]],
        correction_mode: str = "final",
        issues: Optional[list[ValidationIssue]] = None,
    ):
        if self._pending_render is not None:
            self.after_cancel(self._pending_render)
            self._pending_render = None
        if self._render_job is not None:
            self.after_cancel(self._render_job)
            self._render_job = None
        self._render_queue.clear()
        self._render_gen += 1

        self._session = session
        self._correction_mode = correction_mode
        self._pending_last_score = last_score

        self._rebuild_chrome()
        self._refresh_warnings(issues or [])
        self._show_loading()
        self._pending_render = self.after(40, self._deferred_render)

    # ── Build skeleton ────────────────────────────────────────────────────────

    def _build(self):
        self.configure(fg_color=BG_APP)

        self._header_frame = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        self._header_frame.pack(fill="x")

        # Warning banner — hidden by default, shown when issues exist
        self._warning_frame = ctk.CTkFrame(self, fg_color="#2d1f00", corner_radius=0)

        self._scroll = SmoothScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=12, pady=8)

        self._footer = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        self._footer.pack(fill="x")

        ctk.CTkLabel(
            self._scroll,
            text="Sélectionne un quiz dans la barre latérale",
            text_color=TEXT_DIM, font=FONT_TITLE,
        ).pack(expand=True, pady=60)

    # ── Chrome (header + footer) ──────────────────────────────────────────────

    def _rebuild_chrome(self):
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

    # ── Warning banner ────────────────────────────────────────────────────────

    def _refresh_warnings(self, issues: list[ValidationIssue]):
        for w in self._warning_frame.winfo_children():
            w.destroy()

        if not issues:
            self._warning_frame.pack_forget()
            return

        errors   = [i for i in issues if i.level == "error"]
        warnings = [i for i in issues if i.level == "warning"]

        # Pack the banner between header and scroll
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
            text_color="#fcd34d",
            font=FONT_SMALL,
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            inner, text="✕", width=28, height=24,
            fg_color="transparent", hover_color="#3d2800",
            text_color="#fcd34d", font=FONT_SMALL,
            command=self._warning_frame.pack_forget,
        ).pack(side="right")

    # ── Loading indicator ─────────────────────────────────────────────────────

    def _show_loading(self):
        for w in self._scroll.winfo_children():
            w.destroy()

        frame = ctk.CTkFrame(self._scroll, fg_color="transparent")
        frame.pack(expand=True, pady=80)

        ctk.CTkLabel(
            frame, text="Chargement du quiz…",
            text_color=TEXT_SECONDARY, font=FONT_TITLE,
        ).pack(pady=(0, 14))

        bar = ctk.CTkProgressBar(frame, width=220, mode="indeterminate",
                                  progress_color=ACCENT)
        bar.pack()
        bar.start()

        self.update_idletasks()

    # ── Question rendering ────────────────────────────────────────────────────

    def _deferred_render(self):
        self._pending_render = None
        self._render_questions()

    def _render_questions(self):
        for w in self._scroll.winfo_children():
            w.destroy()
        self._renderers = []

        if not self._session or not self._session.questions:
            return

        self._render_queue = list(self._session.questions)
        gen = self._render_gen
        self._process_render_queue(gen)

    def _process_render_queue(self, gen: int) -> None:
        self._render_job = None
        if gen != self._render_gen or not self._render_queue:
            return

        sq = self._render_queue.pop(0)
        renderer_cls = _RENDERER_MAP.get(sq.question.question_type, UnsupportedRenderer)
        renderer = renderer_cls()

        is_interactive = sq.question.question_type in ("mcq", "open")
        if self._correction_mode == "direct" and is_interactive:
            def make_callback(sq_=sq):
                def on_answered(_chosen):
                    if sq_.question.question_type == "mcq":
                        self._session.answers[sq_.question.id] = _chosen
                    else:
                        self._session.answers[sq_.question.id] = -2
                    self._maybe_finish_direct()
                return on_answered
            card = renderer.render(self._scroll, sq, on_answered=make_callback())
        else:
            card = renderer.render(self._scroll, sq)

        card.pack(fill="x", pady=6)
        self._renderers.append((sq.question.id, sq.question.question_type, renderer,
                                sq.correct_index, sq))

        if self._render_queue:
            self._render_job = self.after(0, lambda: self._process_render_queue(gen))

    # ── Correction logic ──────────────────────────────────────────────────────

    def _do_correction(self):
        results = []
        for (qid, qtype, renderer, correct_idx, sq) in self._renderers:
            if qtype == "mcq":
                if self._correction_mode == "final":
                    renderer.show_correction(correct_idx)
                chosen = renderer.get_answer()
                is_correct = chosen is not None and chosen == correct_idx
                results.append({
                    "id": qid,
                    "topic": sq.question.topic,
                    "correct": is_correct,
                    "chosen": sq.shuffled_options[chosen] if chosen is not None else None,
                    "expected": sq.shuffled_options[correct_idx],
                })
            elif qtype == "open":
                if self._correction_mode == "final":
                    renderer.show_correction()
                text = renderer.get_text_answer()
                results.append({
                    "id": qid,
                    "topic": sq.question.topic,
                    "correct": None,   # not auto-graded
                    "chosen": text,
                    "expected": sq.question.options[0] if sq.question.options else "",
                })

        self._show_score(results)
        self._on_save(results)

    def _maybe_finish_direct(self):
        interactive_ids = {
            qid for (qid, qtype, *_) in self._renderers
            if qtype in ("mcq", "open")
        }
        if interactive_ids and interactive_ids.issubset(self._session.answers.keys()):
            self._do_correction()

    def _show_score(self, results: list[dict]):
        mcq_results  = [r for r in results if r["correct"] is not None]
        open_results = [r for r in results if r["correct"] is None]

        score = sum(1 for r in mcq_results if r["correct"])
        total = len(mcq_results)
        pct   = round(score / total * 100) if total else 0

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
