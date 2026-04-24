# ui/notes_view.py
from __future__ import annotations

import threading
from datetime import date
from pathlib import Path
from typing import Callable

import customtkinter as ctk

from core.md_block_parser import BlockParser, SlideBlock
from ui.md_renderer import render as md_render
from ui.note_search import NoteSearch
from ui.theme import (
    BG_APP, BG_HEADER, BG_CARD, BG_SIDEBAR,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_EXPLAIN,
    ACCENT, ACCENT_HOVER, SIDEBAR_HOVER,
    FONT_TITLE, FONT_BUTTON, FONT_SMALL, FONT_TINY,
)


class NotesView(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        get_claude_fn: Callable[[], Callable[[str], str]],
        get_all_md_paths: Callable[[], list[Path]],
        get_multi_turn_fn: Callable[[], Callable[[list[dict]], str] | None],
        get_system_prompt: Callable[[], str],
        **kwargs,
    ):
        kwargs.setdefault("fg_color", BG_APP)
        super().__init__(parent, **kwargs)

        self._get_claude_fn = get_claude_fn
        self._get_all_md_paths = get_all_md_paths
        self._get_multi_turn_fn = get_multi_turn_fn
        self._get_system_prompt = get_system_prompt

        self._course_path: Path | None = None
        self._current_file: Path | None = None
        self._parser = BlockParser()
        self._slide_blocks: list[SlideBlock] = []
        self._all_blocks: list[SlideBlock] = []
        self._current_page: int = 0
        self._toc_gen: int = 0
        self.PAGE_SIZE: int = 50
        self._nav_history: list[int] = []
        self._search_open = False

        self._build()

    def _build(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color=BG_HEADER, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            header, text="   Notes",
            font=FONT_TITLE, text_color=TEXT_PRIMARY, anchor="w",
        ).pack(side="left", padx=12, pady=10)

        self._file_var = ctk.StringVar(value="— Aucun fichier —")
        self._file_menu = ctk.CTkOptionMenu(
            header,
            variable=self._file_var,
            values=["— Aucun fichier —"],
            font=FONT_SMALL,
            fg_color=BG_APP,
            button_color=ACCENT,
            button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=BG_CARD,
            text_color=TEXT_PRIMARY,
            width=280,
            command=self._on_file_selected,
        )
        self._file_menu.pack(side="left", padx=8, pady=8)

        # Page navigation (hidden when file has ≤ PAGE_SIZE slides)
        self._page_nav = ctk.CTkFrame(header, fg_color="transparent")
        self._page_nav.pack(side="right", padx=8)
        ctk.CTkButton(
            self._page_nav, text="<", width=28, height=28,
            fg_color="transparent", hover_color=SIDEBAR_HOVER,
            text_color=TEXT_SECONDARY, font=FONT_SMALL,
            command=self._prev_page,
        ).pack(side="left")
        self._page_label = ctk.CTkLabel(
            self._page_nav, text="1/1", text_color=TEXT_DIM, font=FONT_TINY,
        )
        self._page_label.pack(side="left", padx=4)
        ctk.CTkButton(
            self._page_nav, text=">", width=28, height=28,
            fg_color="transparent", hover_color=SIDEBAR_HOVER,
            text_color=TEXT_SECONDARY, font=FONT_SMALL,
            command=self._next_page,
        ).pack(side="left")
        self._page_nav.pack_forget()  # hidden until a multi-page file is loaded

        self._breadcrumb = ctk.CTkLabel(
            header, text="", text_color=TEXT_DIM, font=FONT_TINY, anchor="w",
        )
        self._breadcrumb.pack(side="left", padx=8, fill="x", expand=True)

        # Body (TOC + Content)
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # TOC sidebar
        toc_frame = ctk.CTkFrame(body, fg_color=BG_SIDEBAR, width=200, corner_radius=0)
        toc_frame.grid(row=0, column=0, sticky="nsw")
        toc_frame.pack_propagate(False)

        ctk.CTkLabel(
            toc_frame, text="SLIDES",
            text_color=TEXT_DIM, font=FONT_TINY, anchor="w",
        ).pack(fill="x", padx=10, pady=(10, 4))

        self._toc_scroll = ctk.CTkScrollableFrame(toc_frame, fg_color="transparent")
        self._toc_scroll.pack(fill="both", expand=True, padx=4)

        # Content area
        content_wrapper = ctk.CTkFrame(body, fg_color="transparent")
        content_wrapper.grid(row=0, column=1, sticky="nsew")
        content_wrapper.grid_rowconfigure(0, weight=1)
        content_wrapper.grid_columnconfigure(0, weight=1)

        from ui.components.virtual_scroll import VirtualScroll
        self._vs = VirtualScroll(content_wrapper)
        self._vs.grid(row=0, column=0, sticky="nsew")

        # Loading label (hidden by default)
        self._loading_label = ctk.CTkLabel(
            content_wrapper,
            text="Chargement...",
            text_color=TEXT_DIM,
            font=FONT_SMALL,
        )

        self._search_bar = NoteSearch(
            content_wrapper,
            on_navigate=self._scroll_to_widget_idx,
            on_close=self._close_search,
        )

    def set_course(self, course_path: str | None) -> None:
        self._course_path = Path(course_path) if course_path else None
        self._bind_keys()
        self._refresh_file_list()

    def open_file(self, path: str | Path) -> None:
        p = Path(path)
        self._course_path = p.parent.parent  # {course}/03_COURS/file.md → {course}
        self._bind_keys()
        self._refresh_file_list()
        self._file_var.set(p.name)
        self._load_file_async(p)

    def _bind_keys(self) -> None:
        root = self.winfo_toplevel()
        root.bind("<Control-f>", lambda _e: self._open_search())
        root.bind("<Control-F>", lambda _e: self._open_search())
        root.bind("<Control-s>", lambda _e: self._vs.flush_dirty())
        root.bind("<Control-S>", lambda _e: self._vs.flush_dirty())
        root.bind("<Up>",        lambda _e: self._navigate_slide(-1))
        root.bind("<Down>",      lambda _e: self._navigate_slide(1))
        root.bind("<Alt-Left>",  lambda _e: self._nav_back())

    def _unbind_keys(self) -> None:
        root = self.winfo_toplevel()
        for seq in ("<Control-f>", "<Control-F>", "<Control-s>",
                    "<Control-S>", "<Up>", "<Down>", "<Alt-Left>"):
            root.unbind(seq)

    def _refresh_file_list(self) -> None:
        if not self._course_path:
            self._file_menu.configure(values=["— Aucun cours connecté —"])
            self._file_var.set("— Aucun cours connecté —")
            return
        cours_dir = self._course_path / "03_COURS"
        if not cours_dir.exists():
            self._file_menu.configure(values=["— Dossier 03_COURS introuvable —"])
            self._file_var.set("— Dossier 03_COURS introuvable —")
            return
        md_files = sorted(cours_dir.glob("*.md"))
        if not md_files:
            self._file_menu.configure(values=["— Aucun fichier .md —"])
            self._file_var.set("— Aucun fichier .md —")
            return
        names = [f.name for f in md_files]
        self._file_menu.configure(values=names)
        self._file_var.set(names[0])
        self._on_file_selected(names[0])

    def _on_file_selected(self, name: str) -> None:
        if not self._course_path or name.startswith("—"):
            return
        path = self._course_path / "03_COURS" / name
        if path.exists():
            self._load_file_async(path)

    def _load_file_async(self, path: Path) -> None:
        self._vs.flush_dirty()   # save any pending edits from previous file
        self._vs.clear()
        self._current_file = path

        # Show loading state
        self._vs.grid_remove()
        self._loading_label.grid(row=0, column=0, sticky="nsew")

        def run():
            text = path.read_text(encoding="utf-8")
            blocks = self._parser.parse(text)
            self.after(0, lambda: self._on_loaded(path, blocks))

        threading.Thread(target=run, daemon=True).start()

    def _on_loaded(self, path: Path, blocks: list) -> None:
        self._loading_label.grid_remove()
        self._vs.grid(row=0, column=0, sticky="nsew")
        self._all_blocks = blocks
        self._current_page = 0
        self._switch_page(0)

    def _switch_page(self, page: int) -> None:
        n_pages = max(1, (len(self._all_blocks) + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        page = max(0, min(page, n_pages - 1))
        self._current_page = page
        start = page * self.PAGE_SIZE
        page_blocks = self._all_blocks[start:start + self.PAGE_SIZE]
        self._slide_blocks = page_blocks
        self._current_slide_idx = 0

        for w in self._toc_scroll.winfo_children():
            w.destroy()
        self._toc_gen += 1
        self._build_toc_progressive(page_blocks, 0, self._toc_gen)

        if n_pages > 1:
            self._page_nav.pack(side="right", padx=8)
            self._page_label.configure(text=f"{page + 1}/{n_pages}")
        else:
            self._page_nav.pack_forget()

        if not page_blocks:
            return
        self._vs.set_slides(page_blocks, on_chat=self._open_chat_modal, save_fn=self._save_slide_to_file)
        self._update_breadcrumb(0)

    def _prev_page(self) -> None:
        self._switch_page(self._current_page - 1)

    def _next_page(self) -> None:
        self._switch_page(self._current_page + 1)

    def _build_toc_progressive(self, slides: list, i: int, gen: int) -> None:
        if gen != self._toc_gen or i >= len(slides):
            return
        self._add_toc_entry(slides[i])
        self.after(1, lambda: self._build_toc_progressive(slides, i + 1, gen))

    def _add_toc_entry(self, slide: SlideBlock) -> None:
        btn = ctk.CTkButton(
            self._toc_scroll,
            text=f"{slide.number}  {slide.title[:22]}",
            anchor="w",
            fg_color="transparent", hover_color=SIDEBAR_HOVER,
            text_color=TEXT_SECONDARY, font=FONT_TINY,
            command=lambda idx=slide.number - 1: self._scroll_to_widget_idx(idx),
        )
        btn.pack(fill="x", pady=1)

    def _scroll_to_widget_idx(self, idx: int) -> None:
        if 0 <= idx < len(self._slide_blocks):
            self._nav_history.append(idx)
            self._vs.scroll_to(idx)
            self._update_breadcrumb(idx)

    def _navigate_slide(self, direction: int) -> None:
        if not self.winfo_ismapped():
            return
        if not self._slide_blocks:
            return
        new_idx = max(0, min(len(self._slide_blocks) - 1,
                             getattr(self, "_current_slide_idx", 0) + direction))
        self._current_slide_idx = new_idx
        self._scroll_to_widget_idx(new_idx)

    def _nav_back(self) -> None:
        if not self.winfo_ismapped():
            return
        if len(self._nav_history) > 1:
            self._nav_history.pop()
            self._scroll_to_widget_idx(self._nav_history[-1])

    def _update_breadcrumb(self, idx: int) -> None:
        if not self._slide_blocks or idx >= len(self._slide_blocks):
            return
        slide = self._slide_blocks[idx]
        fname = self._current_file.stem if self._current_file else ""
        self._breadcrumb.configure(
            text=f"{fname}  >  Slide {slide.number} — {slide.title}"
        )

    def _save_slide_to_file(self, idx: int, new_raw: str, old_raw: str) -> None:
        if not self._current_file or new_raw == old_raw:
            return
        path = self._current_file

        def _write():
            text = path.read_text(encoding="utf-8")
            updated = text.replace(old_raw, new_raw, 1)
            path.write_text(updated, encoding="utf-8")

        threading.Thread(target=_write, daemon=True).start()

    def _open_search(self) -> None:
        if not self.winfo_ismapped():
            return
        if not self._search_open:
            self._search_open = True
            self._search_bar.place(relx=0, rely=0, relwidth=1)
            self._search_bar.open(self._slide_blocks)

    def _close_search(self) -> None:
        self._search_open = False
        self._search_bar.place_forget()

    def _open_chat_modal(self, section: SlideBlock) -> None:
        multi_turn_fn = self._get_multi_turn_fn()
        modal = ctk.CTkToplevel(self)
        modal.title(f"Slide {section.number} — {section.title}")
        modal.geometry("520x620")
        modal.resizable(True, True)
        modal.configure(fg_color=BG_APP)
        modal.grab_set()

        history: list[dict[str, str]] = []
        last_ai_message: list[str] = [""]

        ctk.CTkLabel(
            modal,
            text=f"Slide {section.number} — {section.title}",
            text_color=TEXT_EXPLAIN, font=FONT_TITLE, anchor="w",
        ).pack(fill="x", padx=12, pady=(10, 4))

        ctk.CTkFrame(modal, height=1, fg_color="#2a3347").pack(fill="x")

        preview = ctk.CTkTextbox(
            modal, height=80, font=FONT_SMALL,
            fg_color=BG_CARD, text_color=TEXT_DIM,
            state="normal", wrap="word",
        )
        preview.insert("1.0", section.raw_markdown)
        preview.configure(state="disabled")
        preview.pack(fill="x", padx=10, pady=6)

        ctk.CTkFrame(modal, height=1, fg_color="#2a3347").pack(fill="x")

        chat_frame = ctk.CTkScrollableFrame(modal, fg_color="transparent")
        chat_frame.pack(fill="both", expand=True, padx=8, pady=4)

        input_row = ctk.CTkFrame(modal, fg_color="transparent")
        input_row.pack(fill="x", padx=10, pady=(2, 4))
        input_row.columnconfigure(0, weight=1)

        entry = ctk.CTkEntry(
            input_row, placeholder_text="Saisir un message...",
            font=FONT_SMALL, fg_color="#111827", border_color="#2a3347",
        )
        entry.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        send_btn = ctk.CTkButton(
            input_row, text="Envoyer", width=80,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_SMALL,
        )
        send_btn.grid(row=0, column=1)

        save_btn = ctk.CTkButton(
            modal, text="Enregistrer comme note",
            fg_color=ACCENT, hover_color=ACCENT_HOVER, font=FONT_BUTTON,
        )
        save_btn.pack(fill="x", padx=10, pady=(0, 10))

        def add_bubble(role: str, text: str) -> None:
            is_ai = role == "assistant"
            bubble = ctk.CTkLabel(
                chat_frame,
                text=text,
                text_color=TEXT_PRIMARY if is_ai else TEXT_SECONDARY,
                fg_color=BG_CARD if is_ai else ACCENT,
                font=FONT_SMALL,
                anchor="w",
                justify="left",
                wraplength=380,
                corner_radius=6,
            )
            bubble.pack(
                fill="x" if is_ai else None,
                anchor="w" if is_ai else "e",
                padx=8, pady=3,
            )
            chat_frame._parent_canvas.yview_moveto(1.0)

        def send(_event=None) -> None:
            text = entry.get().strip()
            if not text:
                return
            entry.delete(0, "end")
            send_btn.configure(state="disabled")

            add_bubble("user", text)
            history.append({"role": "user", "content": text})

            loading = ctk.CTkLabel(
                chat_frame, text="...",
                text_color=TEXT_DIM, font=FONT_SMALL, anchor="w",
            )
            loading.pack(fill="x", padx=8, pady=2)
            chat_frame._parent_canvas.yview_moveto(1.0)

            if multi_turn_fn is None:
                loading.destroy()
                add_bubble("assistant", "Aucune clé API configurée. Ouvrez les paramètres pour configurer le LLM.")
                send_btn.configure(state="normal")
                return

            def run():
                try:
                    reply = multi_turn_fn(history)
                except Exception as exc:
                    reply = f"Erreur : {exc}"
                modal.after(0, lambda: _on_reply(reply, loading))

            threading.Thread(target=run, daemon=True).start()

        def _on_reply(reply: str, loading_lbl: ctk.CTkLabel) -> None:
            loading_lbl.destroy()
            history.append({"role": "assistant", "content": reply})
            last_ai_message[0] = reply
            add_bubble("assistant", reply)
            send_btn.configure(state="normal")

        def save_as_note() -> None:
            note_text = last_ai_message[0]
            if not note_text or not self._current_file:
                return
            self._append_note_to_file(self._current_file, section.number, note_text)
            modal.destroy()
            self._load_file_async(self._current_file)

        send_btn.configure(command=send)
        entry.bind("<Return>", send)
        save_btn.configure(command=save_as_note)

        def init_chat() -> None:
            system_prompt = self._get_system_prompt() or (
                "Tu es un assistant pédagogique. Aide l'utilisateur à comprendre, "
                "approfondir et reformuler les contenus de cours. "
                "Réponds en français, de façon claire et concise."
            )
            md_paths = self._get_all_md_paths()
            context_parts = []
            for p in md_paths:
                try:
                    context_parts.append(f"--- {p.name} ---\n{p.read_text(encoding='utf-8')}")
                except Exception:
                    pass
            context = "\n\n".join(context_parts)

            first_message = (
                f"{system_prompt}\n\n"
                f"--- CONTEXTE DU COURS ---\n{context}\n\n"
                f"--- SLIDE ACTIVE ---\n"
                f"Slide {section.number} — {section.title}\n"
                f"{section.raw_markdown}\n\n"
                "Commence par faire une synthèse concise (3-5 phrases) de cette slide."
            )
            history.append({"role": "user", "content": first_message})

            if multi_turn_fn is None:
                add_bubble("assistant", "Aucune clé API configurée. Ouvrez les paramètres pour configurer le LLM.")
                return

            loading = ctk.CTkLabel(
                chat_frame, text="...",
                text_color=TEXT_DIM, font=FONT_SMALL, anchor="w",
            )
            loading.pack(fill="x", padx=8, pady=2)

            def run():
                try:
                    reply = multi_turn_fn(history)
                except Exception as exc:
                    reply = f"Erreur : {exc}"
                modal.after(0, lambda: _on_reply(reply, loading))

            threading.Thread(target=run, daemon=True).start()

        modal.after(100, init_chat)

    def _append_note_to_file(self, path: Path, slide_number: int, note_text: str) -> None:
        content = path.read_text(encoding="utf-8")
        lines = content.splitlines()
        slide_header_prefix = f"## Slide {slide_number} —"

        insert_idx = len(lines)
        in_slide = False
        for i, line in enumerate(lines):
            if line.startswith(slide_header_prefix):
                in_slide = True
            elif in_slide and line.startswith("## Slide "):
                insert_idx = i
                break

        today = date.today().strftime("%Y-%m-%d")
        note_lines = ["", f"> **[Note - {today}]:** {note_text.splitlines()[0]}"]
        for extra_line in note_text.splitlines()[1:]:
            note_lines.append(f"> {extra_line}")

        lines[insert_idx:insert_idx] = note_lines
        path.write_text("\n".join(lines), encoding="utf-8")
