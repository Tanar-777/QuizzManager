# ui/notes_view.py
from __future__ import annotations
import threading
from pathlib import Path
from typing import Callable
import customtkinter as ctk

from core.md_reader import MdReader, SlideSection
from ui.md_renderer import MdRenderer
from ui.theme import (
    BG_APP, BG_SIDEBAR, BG_HEADER, BG_CARD,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_EXPLAIN,
    ACCENT, ACCENT_HOVER, SIDEBAR_HOVER,
    FONT_TITLE, FONT_SIDEBAR, FONT_SMALL,
)


class NotesView(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        get_courses: Callable[[], list[str]],
        get_claude_fn: Callable[[], Callable[[str], str]],
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_APP)
        super().__init__(parent, **kwargs)
        self._get_courses = get_courses
        self._get_claude_fn = get_claude_fn
        self._reader = MdReader()
        self._current_note_file = None
        self._section_indices: dict[int, str] = {}
        self._all_md_paths: list[Path] = []
        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=220)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Panneau gauche : arbre fichiers
        left = ctk.CTkFrame(self, fg_color=BG_SIDEBAR, width=220, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsw")
        left.pack_propagate(False)
        ctk.CTkLabel(left, text="Notes", font=FONT_TITLE,
                     text_color=TEXT_PRIMARY, anchor="w").pack(
            fill="x", padx=12, pady=(12, 6))
        self._tree = ctk.CTkScrollableFrame(left, fg_color="transparent")
        self._tree.pack(fill="both", expand=True, padx=4, pady=4)

        # Panneau droit : contenu
        right = ctk.CTkFrame(self, fg_color=BG_APP, corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(right, fg_color=BG_HEADER, corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        self._title_lbl = ctk.CTkLabel(
            hdr, text="Sélectionner une note",
            font=FONT_TITLE, text_color=TEXT_PRIMARY, anchor="w",
        )
        self._title_lbl.pack(side="left", padx=16, pady=10)

        self._textbox = ctk.CTkTextbox(
            right, fg_color=BG_APP, text_color=TEXT_SECONDARY,
            font=("Segoe UI", 10), wrap="word", state="disabled",
        )
        self._textbox.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)

        self._renderer = MdRenderer(
            self._textbox,
            resolve_wikilink=self._resolve_wikilink,
        )
        self._renderer.set_navigate_callback(self._open_note)

    # ── API publique ──────────────────────────────────────────────────────────

    def refresh(self) -> None:
        """Recharge l'arbre depuis les cours connectés. Appelé au switch mode."""
        for w in self._tree.winfo_children():
            w.destroy()
        self._all_md_paths = []
        for course_path in self._get_courses():
            paths = self._reader.scan_course(course_path)
            self._all_md_paths.extend(paths)
            self._render_course_node(course_path, paths)

    # ── Arbre fichiers ────────────────────────────────────────────────────────

    def _render_course_node(self, course_path: str, paths: list[Path]) -> None:
        name = Path(course_path).name
        lbl = ctk.CTkLabel(
            self._tree, text=f"▾ 📁 {name}",
            text_color=TEXT_PRIMARY, font=FONT_SIDEBAR,
            cursor="hand2", anchor="w",
        )
        lbl.pack(fill="x", padx=4, pady=(6, 0))
        files_frame = ctk.CTkFrame(self._tree, fg_color="transparent")
        files_frame.pack(fill="x", padx=(14, 0))

        def toggle(_e=None):
            if files_frame.winfo_ismapped():
                files_frame.pack_forget()
                lbl.configure(text=f"▸ 📁 {name}")
            else:
                files_frame.pack(fill="x", padx=(14, 0))
                lbl.configure(text=f"▾ 📁 {name}")

        lbl.bind("<Button-1>", toggle)

        if not paths:
            ctk.CTkLabel(
                files_frame, text="Aucune note",
                text_color=TEXT_DIM, font=FONT_SMALL,
            ).pack(anchor="w", padx=4, pady=4)
            return

        for p in paths:
            ctk.CTkButton(
                files_frame, text=f"📄 {p.stem}", anchor="w",
                fg_color="transparent", hover_color=SIDEBAR_HOVER,
                text_color=TEXT_SECONDARY, font=FONT_SMALL,
                command=lambda path=p: self._open_note(path),
            ).pack(fill="x", pady=1)

    # ── Ouverture d'une note ──────────────────────────────────────────────────

    def _open_note(self, path: Path) -> None:
        nf = self._reader.parse(path)
        self._current_note_file = nf
        self._title_lbl.configure(text=nf.stem)
        self._section_indices = self._renderer.render(nf)
        self._place_add_buttons(nf)

    def _place_add_buttons(self, nf) -> None:
        tw = self._textbox._textbox
        tw.configure(state="normal")
        for section in nf.sections:
            idx = self._section_indices.get(section.number)
            if idx is None:
                continue
            btn = ctk.CTkButton(
                tw, text="+ note", width=58, height=18,
                font=("Segoe UI", 8),
                fg_color=BG_CARD, hover_color=SIDEBAR_HOVER, text_color=TEXT_DIM,
                command=lambda s=section: self._open_modal(s),
            )
            tw.window_create(idx, window=btn)
        tw.configure(state="disabled")

    # ── Résolution wiki-liens ─────────────────────────────────────────────────

    def _resolve_wikilink(self, name: str) -> Path | None:
        nl = name.lower()
        return next((p for p in self._all_md_paths if p.stem.lower() == nl), None)

    # ── Modal ajout de note ───────────────────────────────────────────────────

    def _open_modal(self, section: SlideSection) -> None:
        modal = ctk.CTkToplevel(self)
        modal.title(f"Note — Slide {section.number}")
        modal.geometry("460x400")
        modal.resizable(False, False)
        modal.grab_set()

        ctk.CTkLabel(
            modal,
            text=f"Slide {section.number} — {section.title}",
            font=("Segoe UI", 11, "bold"),
            text_color=TEXT_EXPLAIN, anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 4))

        # Aperçu slide (lecture seule)
        preview = ctk.CTkTextbox(
            modal, height=110, fg_color=BG_CARD,
            text_color=TEXT_DIM, font=("Segoe UI", 9), state="normal",
        )
        preview.pack(fill="x", padx=16, pady=(0, 8))
        preview.insert("1.0", "\n".join(section.raw_lines[1:]))
        preview.configure(state="disabled")

        ctk.CTkLabel(
            modal, text="Votre note :",
            font=("Segoe UI", 10), text_color=TEXT_SECONDARY, anchor="w",
        ).pack(fill="x", padx=16)

        note_box = ctk.CTkTextbox(
            modal, height=100, fg_color=BG_CARD,
            text_color=TEXT_PRIMARY, font=("Segoe UI", 10), wrap="word",
        )
        note_box.pack(fill="x", padx=16, pady=(4, 10))

        btns = ctk.CTkFrame(modal, fg_color="transparent")
        btns.pack(fill="x", padx=16, pady=(0, 14))

        ai_btn = ctk.CTkButton(
            btns, text="Générer avec IA",
            font=("Segoe UI", 10), fg_color=BG_CARD,
            hover_color=SIDEBAR_HOVER, text_color=TEXT_SECONDARY,
        )
        ai_btn.pack(side="left")

        def _generate():
            fn = self._get_claude_fn()
            prompt = (
                "Tu es un assistant pédagogique. Voici le contenu d'une slide de cours :\n\n"
                + "\n".join(section.raw_lines)
                + "\n\nRédige une note personnelle courte (2-4 phrases) en français qui :\n"
                "- reformule l'idée principale avec des mots simples\n"
                "- souligne ce qui est important à retenir\n"
                "- reste concise et directe\n"
                "Réponds uniquement avec le texte de la note, sans formatage markdown."
            )
            ai_btn.configure(state="disabled", text="Génération…")

            def _run():
                result = fn(prompt)
                modal.after(0, lambda: (
                    note_box.delete("1.0", "end"),
                    note_box.insert("1.0", result),
                ))
                modal.after(0, lambda: ai_btn.configure(
                    state="normal", text="Générer avec IA"))

            threading.Thread(target=_run, daemon=True).start()

        ai_btn.configure(command=_generate)

        def _save():
            text = note_box.get("1.0", "end").strip()
            if not text or self._current_note_file is None:
                return
            self._reader.append_note(
                self._current_note_file.path, section.number, text,
            )
            modal.destroy()
            self._open_note(self._current_note_file.path)

        ctk.CTkButton(
            btns, text="Enregistrer",
            font=("Segoe UI", 10, "bold"),
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            text_color=TEXT_PRIMARY, command=_save,
        ).pack(side="right")
