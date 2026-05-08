from __future__ import annotations

import logging
import time
import tkinter as tk
from pathlib import Path
from typing import Callable, Optional

_log = logging.getLogger("quiz_perf")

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

# Horizontal padding inside the canvas (left + right)
_CARD_PAD_X = 12
_CARD_PAD_Y = 8


class QuizView(ctk.CTkFrame):

    def __init__(self, parent, on_save: Callable, **kwargs):
        super().__init__(parent, **kwargs)
        self._on_save = on_save
        self._session: Optional[Session] = None
        self._correction_mode: str = "final"
        self._pending_last_score: Optional[tuple] = None

        # Progressive render state
        self._cards: list[tuple] = []        # (ShuffledQuestion, QuestionRenderer, card_widget)
        self._card_window_ids: list[int] = []  # canvas window item IDs
        self._card_y: int = _CARD_PAD_Y       # next card y-offset in canvas coords
        self._render_queue: list = []
        self._render_job: Optional[str] = None

        # UI refs populated in _build()
        self._scroll_container: Optional[ctk.CTkFrame] = None
        self._cards_canvas: Optional[tk.Canvas] = None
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

        # Destroy existing card widgets (they're children of the canvas)
        for _sq, _renderer, card in self._cards:
            card.destroy()
        self._cards.clear()
        self._card_window_ids.clear()
        self._card_y = _CARD_PAD_Y

        self._scroll_container.grid_remove()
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
        self._card_window_ids.clear()
        self._card_y = _CARD_PAD_Y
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

        # Scroll container: canvas + scrollbar side by side.
        # Hidden until all cards are rendered; revealed in _on_all_rendered().
        # Using a plain canvas per card (create_window) avoids the Windows GDI
        # 32 767-physical-pixel HWND limit that CTkScrollableFrame hits at high DPI
        # when all cards are children of a single large tk.Frame.
        self._scroll_container = ctk.CTkFrame(content, fg_color="transparent", corner_radius=0)
        self._scroll_container.grid_columnconfigure(0, weight=1)
        self._scroll_container.grid_rowconfigure(0, weight=1)

        self._cards_canvas = tk.Canvas(
            self._scroll_container, bg=BG_APP, highlightthickness=0,
        )
        self._cards_scrollbar = ctk.CTkScrollbar(
            self._scroll_container, orientation="vertical",
            command=self._cards_canvas.yview,
        )
        self._cards_canvas.configure(yscrollcommand=self._cards_scrollbar.set)

        self._cards_canvas.grid(row=0, column=0, sticky="nsew")
        self._cards_scrollbar.grid(row=0, column=1, sticky="ns")

        self._cards_canvas.bind("<Configure>", self._on_canvas_resize)
        # bind_all is blocked on CTkFrame widgets; call it from the plain tk.Canvas
        self._cards_canvas.bind_all("<MouseWheel>", self._on_quiz_scroll, add="+")

        self._footer = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        self._footer.pack(fill="x")

    # ── Canvas helpers ─────────────────────────────────────────────────────────

    def _on_canvas_resize(self, event: tk.Event) -> None:
        new_w = event.width - _CARD_PAD_X * 2
        if new_w <= 0:
            return
        for wid in self._card_window_ids:
            self._cards_canvas.itemconfigure(wid, width=new_w)
        if self._card_y > _CARD_PAD_Y:
            self._cards_canvas.configure(
                scrollregion=(0, 0, event.width, self._card_y)
            )

    def _on_quiz_scroll(self, event: tk.Event) -> None:
        if self._is_inside_quiz_canvas(event.widget):
            self._cards_canvas.yview_scroll(-int(event.delta / 120), "units")

    def _is_inside_quiz_canvas(self, widget) -> bool:
        try:
            w = widget
            while w is not None:
                if w is self._cards_canvas:
                    return True
                w = w.master
        except Exception:
            pass
        return False

    # ── Progressive render ─────────────────────────────────────────────────────

    def _render_next_card(self) -> None:
        self._render_job = None
        if not self._render_queue:
            self._on_all_rendered()
            return

        t0 = time.perf_counter()
        idx = len(self._cards)

        try:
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
                        self.after(0, self._refresh_canvas_layout)
                        self._maybe_finish_direct()
                    return on_answered
                card = renderer.render(self._cards_canvas, sq, on_answered=make_cb())
            else:
                card = renderer.render(self._cards_canvas, sq)

            # Place card as an independent canvas window item.
            # Using width=1 as placeholder — updated to real canvas width in _on_all_rendered.
            # Each card is its own HWND (~285 px tall) so Windows GDI 32 767-px limit never applies.
            wid = self._cards_canvas.create_window(
                _CARD_PAD_X, self._card_y, window=card, anchor="nw", width=1,
            )
            self._card_window_ids.append(wid)
            # Use reqheight with placeholder width for spacing estimate;
            # positions are corrected in _on_all_rendered after real width is known.
            self._card_y += max(card.winfo_reqheight(), 250) + _CARD_PAD_Y
            self._cards.append((sq, renderer, card))

            elapsed_ms = (time.perf_counter() - t0) * 1000
            _log.debug(
                "[card %03d] %s rendered in %.1fms | queue_left=%d",
                idx, sq.question.question_type, elapsed_ms, len(self._render_queue),
            )
        except Exception:
            _log.exception("[card_crash] idx=%d — continuing render loop", idx)

        self._render_job = self.after(0, self._render_next_card)

    def _on_all_rendered(self) -> None:
        self._loading_frame.grid_remove()
        self._scroll_container.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=8)
        self.update_idletasks()

        # Now the canvas has its real dimensions. Set card widths and recompute y positions.
        card_w = max(self._cards_canvas.winfo_width() - _CARD_PAD_X * 2, 400)
        for wid in self._card_window_ids:
            self._cards_canvas.itemconfigure(wid, width=card_w)
        # Force height recomputation with final width
        self._cards_canvas.update_idletasks()

        y = _CARD_PAD_Y
        for wid, (_sq, _renderer, card) in zip(self._card_window_ids, self._cards):
            self._cards_canvas.coords(wid, _CARD_PAD_X, y)
            y += card.winfo_reqheight() + _CARD_PAD_Y

        self._card_y = y
        self._cards_canvas.configure(
            scrollregion=(0, 0, self._cards_canvas.winfo_width(), y)
        )
        self.update_idletasks()
        self._log_render_audit()

    def _refresh_canvas_layout(self) -> None:
        """Reposition cards after size changes (e.g. explanation packed on correction)."""
        self._cards_canvas.update_idletasks()
        y = _CARD_PAD_Y
        for wid, (_sq, _renderer, card) in zip(self._card_window_ids, self._cards):
            self._cards_canvas.coords(wid, _CARD_PAD_X, y)
            y += card.winfo_reqheight() + _CARD_PAD_Y
        self._card_y = y
        self._cards_canvas.configure(
            scrollregion=(0, 0, self._cards_canvas.winfo_width(), y)
        )

    def _log_render_audit(self) -> None:
        total = len(self._cards)
        expected = len(self._session.questions) if self._session else "?"
        _log.info("[render_complete] cards_rendered=%d / expected=%s", total, expected)
        canvas = self._cards_canvas
        _log.info(
            "  canvas  scrollregion=%s  h=%d  card_y=%d",
            canvas.cget("scrollregion"), canvas.winfo_height(), self._card_y,
        )
        sample_first = self._cards[:5]
        sample_last = self._cards[-5:] if total > 5 else []
        for label, sample in (("first", sample_first), ("last", sample_last)):
            for i, (_sq, _renderer, card_widget) in enumerate(sample):
                _log.info(
                    "  [%s card %d] mapped=%s  y=%d  h=%d  reqh=%d",
                    label, i,
                    card_widget.winfo_ismapped(),
                    card_widget.winfo_y(),
                    card_widget.winfo_height(),
                    card_widget.winfo_reqheight(),
                )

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
        for sq, renderer, _card in self._cards:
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

        self.after(0, self._refresh_canvas_layout)
        self._show_score(results)
        self._on_save(results)

    def _maybe_finish_direct(self) -> None:
        interactive_ids = {
            sq.question.id for sq, _renderer, _card in self._cards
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
