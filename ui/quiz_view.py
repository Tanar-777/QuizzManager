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

    def __init__(self, parent, on_save: Callable, **kwargs):
        super().__init__(parent, **kwargs)
        self._on_save = on_save
        self._session: Optional[Session] = None
        self._correction_mode: str = "final"
        self._pending_last_score: Optional[tuple] = None

        # Progressive render state
        self._cards: list[tuple] = []        # (ShuffledQuestion, QuestionRenderer)
        self._render_queue: list = []
        self._render_job: Optional[str] = None

        # UI refs populated in _build()
        self._scroll_frame: Optional[ctk.CTkScrollableFrame] = None
        self._loading_frame: Optional[tk.Frame] = None
        self._loading_label: Optional[ctk.CTkLabel] = None
        self._progress_bar: Optional[ctk.CTkProgressBar] = None

        self._build()

    # ── Public API ─────────────────────────────────────────────────────────────

    def show_loading(self) -> None:
        if self._render_job is not None:
            self.after_cancel(self._render_job)
            self._render_job = None
        self._render_queue.clear()
        self._cards.clear()
        for w in self._scroll_frame.winfo_children():
            w.destroy()
        self._scroll_frame.grid_remove()
        self._loading_frame.grid(row=0, column=0, sticky="nsew")
        self._loading_label.configure(text="Chargement du quiz…", text_color=TEXT_SECONDARY)
        self._progress_bar.set(0)
        self._progress_bar.pack(pady=(0, 0))

    def show_error(self, message: str) -> None:
        self.show_loading()
        self._loading_label.configure(text=f"Erreur : {message}", text_color="#ef4444")
        self._progress_bar.pack_forget()

    def load_session(
        self,
        session: Session,
        last_score: Optional[tuple[int, int]],
        correction_mode: str = "final",
        issues: Optional[list[ValidationIssue]] = None,
    ) -> None:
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

        # Loading overlay (shown during render and as placeholder)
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
        # Not packed until show_loading() is called

        # Scroll frame (hidden until all cards are rendered)
        self._scroll_frame = ctk.CTkScrollableFrame(content, fg_color=BG_APP)

        self._footer = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        self._footer.pack(fill="x")

    # ── Progressive render ─────────────────────────────────────────────────────

    def _render_next_card(self) -> None:
        self._render_job = None
        if not self._render_queue:
            self._on_all_rendered()
            return

        sq = self._render_queue.pop(0)
        total = len(self._session.questions)
        done = total - len(self._render_queue)
        self._progress_bar.set(done / total)
        self._loading_label.configure(
            text=f"Chargement… {done} / {total} questions",
            text_color=TEXT_SECONDARY,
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

    def _on_all_rendered(self) -> None:
        self._loading_frame.grid_remove()
        self._scroll_frame.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=8)
        # Force CTkScrollableFrame to recalculate its scrollregion after becoming visible.
        # Without this, the internal canvas may not know the full content height yet
        # (Configure events were suppressed while the frame was hidden).
        self.update_idletasks()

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

    # ── Correction ─────────────────────────────────────────────────────────────

    def _do_correction(self) -> None:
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
                    "id": q.id,
                    "topic": q.topic,
                    "correct": is_correct,
                    "chosen": sq.shuffled_options[chosen] if chosen is not None else None,
                    "expected": sq.shuffled_options[sq.correct_index],
                })
            elif q.question_type == "open":
                text = renderer.get_text_answer()
                renderer.show_correction()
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
            sq.question.id for sq, _ in self._cards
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
