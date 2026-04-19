from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog
import tkinter.messagebox as mb
from typing import Callable

import customtkinter as ctk

from core.pdf_extractor import PdfExtractor
from core.md_synthesizer import MdSynthesizer, LargeFileWarning, stub_claude_fn
from ui.theme import (
    BG_APP, BG_HEADER, BG_CARD,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_SCORE, TEXT_EXPLAIN,
    ACCENT, ACCENT_HOVER, SIDEBAR_HOVER,
    FONT_TITLE, FONT_BUTTON, FONT_SMALL, FONT_TINY,
)


class ImportView(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        get_courses: Callable[[], list[str]],
        get_claude_fn: Callable[[], Callable[[str], str] | None],
        get_synthesis_prompt: Callable[[], str] | None = None,
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_APP)
        super().__init__(parent, **kwargs)

        self._get_courses = get_courses
        self._get_claude_fn = get_claude_fn
        self._get_synthesis_prompt = get_synthesis_prompt
        self._pdf_path: str | None = None
        self._running = False

        self._build_ui()

    # ── UI construction ────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        # Header
        header = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        header.pack(fill="x", padx=0, pady=0)
        ctk.CTkLabel(
            header,
            text="   Importer un PDF",
            font=FONT_TITLE,
            text_color=TEXT_PRIMARY,
            anchor="w",
        ).pack(side="left", padx=12, pady=12)

        # Body scroll container
        body = ctk.CTkScrollableFrame(self, fg_color=BG_APP, corner_radius=0)
        body.pack(fill="both", expand=True, padx=0, pady=0)

        # ── CONFIGURATION section ──────────────────────────────────────────────
        self._section(body, "CONFIGURATION")

        config_card = ctk.CTkFrame(body, fg_color=BG_CARD, corner_radius=8)
        config_card.pack(fill="x", padx=16, pady=(0, 12))

        # Cours cible
        courses_row = ctk.CTkFrame(config_card, fg_color="transparent")
        courses_row.pack(fill="x", padx=12, pady=(12, 6))
        ctk.CTkLabel(
            courses_row,
            text="Cours cible :",
            font=FONT_SMALL,
            text_color=TEXT_SECONDARY,
            width=100,
            anchor="w",
        ).pack(side="left")

        courses = self._get_courses()
        display_courses = courses if courses else ["— Aucun cours connecté —"]
        self._course_var = ctk.StringVar(value=display_courses[0])
        self._course_menu = ctk.CTkOptionMenu(
            courses_row,
            variable=self._course_var,
            values=display_courses,
            fg_color=BG_APP,
            button_color=ACCENT,
            button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=BG_CARD,
            dropdown_hover_color=SIDEBAR_HOVER,
            dropdown_text_color=TEXT_PRIMARY,
            text_color=TEXT_PRIMARY,
            font=FONT_SMALL,
        )
        self._course_menu.pack(side="left", fill="x", expand=True)

        # Fichier PDF
        pdf_row = ctk.CTkFrame(config_card, fg_color="transparent")
        pdf_row.pack(fill="x", padx=12, pady=(6, 6))
        ctk.CTkLabel(
            pdf_row,
            text="Fichier PDF :",
            font=FONT_SMALL,
            text_color=TEXT_SECONDARY,
            width=100,
            anchor="w",
        ).pack(side="left")

        self._pdf_label = ctk.CTkLabel(
            pdf_row,
            text="Aucun fichier sélectionné",
            font=FONT_SMALL,
            text_color=TEXT_DIM,
            anchor="w",
        )
        self._pdf_label.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            pdf_row,
            text="Parcourir…",
            font=FONT_SMALL,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color=TEXT_PRIMARY,
            width=90,
            height=28,
            command=self._pick_pdf,
        ).pack(side="right")

        # Écraser checkbox
        overwrite_row = ctk.CTkFrame(config_card, fg_color="transparent")
        overwrite_row.pack(fill="x", padx=12, pady=(4, 12))
        self._force_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            overwrite_row,
            text="Écraser si le fichier existe déjà",
            variable=self._force_var,
            font=FONT_SMALL,
            text_color=TEXT_SECONDARY,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            checkmark_color=TEXT_PRIMARY,
        ).pack(side="left")

        # ── Run button ─────────────────────────────────────────────────────────
        self._run_btn = ctk.CTkButton(
            body,
            text="  Extraire et Synthétiser",
            font=FONT_BUTTON,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color=TEXT_PRIMARY,
            height=40,
            corner_radius=8,
            command=self._on_run,
        )
        self._run_btn.pack(fill="x", padx=16, pady=(0, 12))

        # ── PROGRESSION section ────────────────────────────────────────────────
        self._section(body, "PROGRESSION")

        prog_card = ctk.CTkFrame(body, fg_color=BG_CARD, corner_radius=8)
        prog_card.pack(fill="x", padx=16, pady=(0, 12))

        self._bar1, self._pct1 = self._progress_row(prog_card, "Étape 1 — Extraction")
        self._bar2, self._pct2 = self._progress_row(prog_card, "Étape 2 — Synthèse")

        # ── JOURNAL section ────────────────────────────────────────────────────
        self._section(body, "JOURNAL")

        self._log_frame = ctk.CTkScrollableFrame(
            body,
            fg_color=BG_CARD,
            corner_radius=8,
            height=160,
        )
        self._log_frame.pack(fill="x", padx=16, pady=(0, 16))

    # ── Section header helper ──────────────────────────────────────────────────

    def _section(self, parent, title: str) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(
            row,
            text=title,
            font=FONT_TINY,
            text_color=TEXT_DIM,
            anchor="w",
        ).pack(side="left")
        sep = ctk.CTkFrame(row, fg_color=TEXT_DIM, height=1, corner_radius=0)
        sep.pack(side="left", fill="x", expand=True, padx=(8, 0), pady=0)

    # ── Progress row helper ────────────────────────────────────────────────────

    def _progress_row(
        self, parent, label_text: str
    ) -> tuple[ctk.CTkProgressBar, ctk.CTkLabel]:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(8, 8))

        ctk.CTkLabel(
            row,
            text=label_text,
            font=FONT_SMALL,
            text_color=TEXT_SECONDARY,
            width=160,
            anchor="w",
        ).pack(side="left")

        bar = ctk.CTkProgressBar(
            row,
            fg_color=BG_APP,
            progress_color=ACCENT,
            height=10,
            corner_radius=5,
        )
        bar.set(0)
        bar.pack(side="left", fill="x", expand=True, padx=(8, 8))

        pct_label = ctk.CTkLabel(
            row,
            text="0%",
            font=FONT_TINY,
            text_color=TEXT_DIM,
            width=36,
            anchor="e",
        )
        pct_label.pack(side="right")

        return bar, pct_label

    # ── Log helper ────────────────────────────────────────────────────────────

    def _log(self, msg: str, color: str = TEXT_SECONDARY) -> None:
        lbl = ctk.CTkLabel(
            self._log_frame,
            text=msg,
            font=FONT_SMALL,
            text_color=color,
            anchor="w",
            justify="left",
            wraplength=600,
        )
        lbl.pack(fill="x", padx=8, pady=1, anchor="w")
        # scroll to bottom
        self._log_frame._parent_canvas.yview_moveto(1.0)

    def _clear_log(self) -> None:
        for widget in self._log_frame.winfo_children():
            widget.destroy()

    # ── Progress bar updater ──────────────────────────────────────────────────

    def _update_bar(
        self,
        bar: ctk.CTkProgressBar,
        pct_label: ctk.CTkLabel,
        n: int,
        total: int,
    ) -> None:
        if total <= 0:
            return
        ratio = n / total
        bar.set(ratio)
        pct_label.configure(text=f"{int(ratio * 100)}%")

    def _update_bar1(self, n: int, total: int) -> None:
        self._update_bar(self._bar1, self._pct1, n, total)

    def _update_bar2(self, n: int, total: int) -> None:
        self._update_bar(self._bar2, self._pct2, n, total)

    # ── File picker ───────────────────────────────────────────────────────────

    def _pick_pdf(self) -> None:
        path = filedialog.askopenfilename(
            title="Sélectionner un PDF",
            filetypes=[("PDF", "*.pdf"), ("Tous les fichiers", "*.*")],
        )
        if path:
            self._pdf_path = path
            self._pdf_label.configure(
                text=Path(path).name,
                text_color=TEXT_PRIMARY,
            )

    # ── Validation + run ──────────────────────────────────────────────────────

    def _on_run(self) -> None:
        if self._running:
            return

        # Validate PDF
        if not self._pdf_path:
            mb.showwarning("PDF manquant", "Veuillez sélectionner un fichier PDF.")
            return

        # Validate course
        course_path = self._course_var.get()
        if course_path.startswith("—"):
            mb.showwarning(
                "Cours manquant",
                "Veuillez sélectionner un cours cible valide.",
            )
            return

        force = self._force_var.get()

        # If not forcing, ask about potential overwrite
        if not force:
            proceed = mb.askokcancel(
                "Fichier existant",
                "Un fichier de sortie existe peut-être déjà.\n\nÉcraser ?",
            )
            if not proceed:
                return
            # User accepted overwrite via dialog — set force=True
            force = True

        # Resolve claude_fn
        claude_fn = self._get_claude_fn()
        if claude_fn is None:
            claude_fn = stub_claude_fn

        # Reset UI state
        self._clear_log()
        self._bar1.set(0)
        self._pct1.configure(text="0%")
        self._bar2.set(0)
        self._pct2.configure(text="0%")
        self._set_running(True)

        t = threading.Thread(
            target=self._run,
            args=(course_path, self._pdf_path, force, claude_fn),
            daemon=True,
        )
        t.start()

    def _set_running(self, running: bool) -> None:
        self._running = running
        if running:
            self._run_btn.configure(state="disabled", text="  En cours…")
        else:
            self._run_btn.configure(state="normal", text="  Extraire et Synthétiser")

    # ── Background pipeline ───────────────────────────────────────────────────

    def _run(
        self,
        course_path: str,
        pdf_path: str,
        force: bool,
        claude_fn: Callable[[str], str],
    ) -> None:
        extractor = PdfExtractor()
        synthesizer = MdSynthesizer()

        try:
            # ── Étape 1 — Extraction ──────────────────────────────────────────
            self.after(0, lambda: self._log("Démarrage de l'extraction…", TEXT_EXPLAIN))

            result = extractor.extract(
                pdf_path=pdf_path,
                course_path=course_path,
                force=force,
                progress_cb=lambda n, total: self.after(
                    0,
                    lambda n=n, t=total: self._update_bar1(n, t),
                ),
            )

            for w in result.warnings:
                self.after(0, lambda msg=w: self._log(f"  {msg}", "#eab308"))

            self.after(
                0,
                lambda: self._log(
                    f"  {result.slide_count} slides extraites", TEXT_SCORE
                ),
            )

            txt_path = result.txt_path

            # ── LargeFileWarning check before synthesis ───────────────────────
            from pathlib import Path as _Path
            file_size = len(_Path(txt_path).read_bytes())
            from core.md_synthesizer import MAX_SIZE_BYTES
            if file_size > MAX_SIZE_BYTES:
                size_kb = file_size // 1024
                _confirm = threading.Event()
                _confirmed: list[bool] = [False]

                def ask(size_kb: int = size_kb) -> None:
                    _confirmed[0] = mb.askyesno(
                        "Fichier volumineux",
                        f"Le fichier fait {size_kb} KB.\n"
                        "Cela peut consommer beaucoup de contexte Claude.\n\n"
                        "Continuer ?",
                    )
                    _confirm.set()

                self.after(0, ask)
                _confirm.wait()

                if not _confirmed[0]:
                    self.after(
                        0,
                        lambda: self._log("Synthèse annulée par l'utilisateur.", TEXT_DIM),
                    )
                    return

            # ── Étape 2 — Synthèse ────────────────────────────────────────────
            self.after(0, lambda: self._log("Démarrage de la synthèse…", TEXT_EXPLAIN))

            synthesis_prompt = (
                self._get_synthesis_prompt() if self._get_synthesis_prompt else ""
            ) or None

            synth_result = synthesizer.synthesize(
                txt_path=txt_path,
                course_path=course_path,
                claude_fn=claude_fn,
                force=force,
                progress_cb=lambda n, total: self.after(
                    0,
                    lambda n=n, t=total: self._update_bar2(n, t),
                ),
                synthesis_prompt=synthesis_prompt,
            )

            self.after(
                0,
                lambda: self._log(
                    f"  Synthèse terminée : {synth_result.md_path}", TEXT_SCORE
                ),
            )

        except FileExistsError as e:
            self.after(
                0,
                lambda: self._log(f"  Fichier existant : {e}", "#ef4444"),
            )
        except Exception as e:
            self.after(
                0,
                lambda: self._log(f"  Erreur : {e}", "#ef4444"),
            )
        finally:
            self.after(0, self._done)

    def _done(self) -> None:
        self._set_running(False)

    # ── Public API ────────────────────────────────────────────────────────────

    def refresh_courses(self) -> None:
        courses = self._get_courses()
        display_courses = courses if courses else ["— Aucun cours connecté —"]
        self._course_menu.configure(values=display_courses)
        current = self._course_var.get()
        if current not in display_courses:
            self._course_var.set(display_courses[0])
            self._course_menu.set(display_courses[0])
