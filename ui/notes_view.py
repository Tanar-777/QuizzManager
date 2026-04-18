# ui/notes_view.py
from __future__ import annotations
import threading
from pathlib import Path
from typing import Callable
import customtkinter as ctk

from core.md_reader import MdReader, NoteFile, SlideSection
from ui.md_renderer import MdRenderer
from ui.theme import (
    BG_APP, BG_HEADER, BG_CARD,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_EXPLAIN,
    ACCENT, ACCENT_HOVER, SIDEBAR_HOVER,
    FONT_TITLE, FONT_SMALL,
)


class NotesView(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        get_claude_fn: Callable[[], Callable[[str], str]],
        get_all_md_paths: Callable[[], list[Path]],
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_APP)
        super().__init__(parent, **kwargs)
        self._get_claude_fn = get_claude_fn
        self._get_all_md_paths = get_all_md_paths
        self._reader = MdReader()
        self._current_note_file: NoteFile | None = None
        self._section_indices: dict[int, str] = {}
        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        self._title_lbl = ctk.CTkLabel(
            hdr, text="Sélectionner une note",
            font=FONT_TITLE, text_color=TEXT_PRIMARY, anchor="w",
        )
        self._title_lbl.pack(side="left", padx=16, pady=10)

        self._textbox = ctk.CTkTextbox(
            self, fg_color=BG_APP, text_color=TEXT_SECONDARY,
            font=("Segoe UI", 10), wrap="word", state="disabled",
        )
        self._textbox.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)

        self._renderer = MdRenderer(
            self._textbox,
            resolve_wikilink=self._resolve_wikilink,
        )
        self._renderer.set_navigate_callback(self.open_note)

    # ── API publique ──────────────────────────────────────────────────────────

    def open_note(self, path: Path) -> NoteFile:
        """Ouvre et rend un fichier .md. Retourne le NoteFile parsé."""
        nf = self._reader.parse(path)
        self._current_note_file = nf
        self._title_lbl.configure(text=nf.stem)
        self._section_indices = self._renderer.render(nf)
        self._place_add_buttons(nf)
        return nf

    def open_modal(self, section: SlideSection) -> None:
        """Ouvre le modal d'édition pour une section donnée."""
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
            self.open_note(self._current_note_file.path)

        ctk.CTkButton(
            btns, text="Enregistrer",
            font=("Segoe UI", 10, "bold"),
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
            text_color=TEXT_PRIMARY, command=_save,
        ).pack(side="right")

    def scroll_to_section(self, section_number: int) -> None:
        """Scrolle le textbox vers la section donnée."""
        idx = self._section_indices.get(section_number)
        if idx:
            self._textbox._textbox.see(idx)

    # ── Placement des boutons "+" ──────────────────────────────────────────────

    def _place_add_buttons(self, nf: NoteFile) -> None:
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
                command=lambda s=section: self.open_modal(s),
            )
            tw.window_create(idx, window=btn)
        tw.configure(state="disabled")

    # ── Résolution wiki-liens ─────────────────────────────────────────────────

    def _resolve_wikilink(self, name: str) -> Path | None:
        nl = name.lower()
        return next(
            (p for p in self._get_all_md_paths() if p.stem.lower() == nl),
            None,
        )
