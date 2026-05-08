from pathlib import Path
from tkinter import filedialog
import tkinter.messagebox as mb
from typing import Callable
import customtkinter as ctk

from core.file_manager import FileManager
from core.llm_config import LLMConfigManager
from ui.settings_panel import SettingsPanel
from ui.theme import (
    BG_SIDEBAR, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_QUIZ_BTN,
    ACCENT, ACCENT_HOVER, SIDEBAR_HOVER,
    DIFF_ICONS, DIFF_COLORS,
    FONT_SIDEBAR, FONT_SMALL, FONT_TINY,
)


class Sidebar(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        on_quiz_selected: Callable[[str, str], None],
        on_settings_changed: Callable[[dict], None],
        file_manager: FileManager,
        on_note_selected: Callable[[str, str], None] | None = None,
        on_mode_changed: Callable[[str], None] | None = None,
        llm_config_manager: LLMConfigManager | None = None,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self._on_quiz_selected = on_quiz_selected
        self._on_note_selected = on_note_selected or (lambda _cp, _np: None)
        self._on_settings_changed = on_settings_changed
        self._on_mode_changed = on_mode_changed or (lambda _: None)
        self._fm = file_manager
        self._llm_mgr = llm_config_manager
        self._connected_paths: set[str] = set()
        self._scan_cache: dict[str, list[dict]] = {}  # norm_path → quiz list
        self._quiz_frames: dict[str, ctk.CTkFrame] = {}  # norm_path → quiz_list_frame
        self._build()

    # ── Public API ────────────────────────────────────────────────────────────

    def add_course(self, path: str) -> bool:
        """Add a course by path. Returns False if already connected or invalid."""
        norm = str(Path(path).resolve())
        if norm in self._connected_paths:
            return False
        if not self._fm.is_course_folder(norm):
            return False
        config = self._fm.load_config(norm)
        self._connected_paths.add(norm)
        self._render_course(norm, config)
        # Scan synchronously — avoids after() thread-scheduling issues before mainloop
        notes: list[dict] = []
        quizzes: list[dict] = []
        try:
            notes = self._fm.scan_notes(norm)
            quizzes = self._fm.scan_quizzes(norm)
        except Exception as e:
            print(f"[QuizManager] Scan error for {norm}: {e}")
        self._scan_cache[norm] = quizzes
        print(f"[DEBUG] add_course about to fill: norm={norm} notes={len(notes)} quizzes={len(quizzes)}")
        frame = self._quiz_frames[norm]
        self._fill_course_content(frame, norm, notes, quizzes)
        print(f"[DEBUG] fill done | mapped={frame.winfo_ismapped()} children={len(frame.winfo_children())} reqh={frame.winfo_reqheight()}")
        return True

    def _scan_async(self, norm: str) -> None:
        import threading

        def run():
            notes: list[dict] = []
            quizzes: list[dict] = []
            try:
                notes = self._fm.scan_notes(norm)
                quizzes = self._fm.scan_quizzes(norm)
            except Exception as e:
                print(f"[QuizManager] Scan error for {norm}: {e}")
            self._scan_cache[norm] = quizzes
            if norm in self._quiz_frames:
                frame = self._quiz_frames[norm]
                # Use Sidebar's after() — safer for cross-thread scheduling on Windows
                self.after(0, lambda: self._fill_course_content(frame, norm, notes, quizzes))

        threading.Thread(target=run, daemon=True).start()

    def refresh_course(self, path: str) -> None:
        """Re-scan a connected course and update the sidebar."""
        norm = str(Path(path).resolve())
        if norm in self._connected_paths:
            self._scan_cache.pop(norm, None)
            self._scan_async(norm)

    def load_settings(self, settings: dict) -> None:
        self._settings_panel.load_settings(settings)

    def get_settings(self) -> dict:
        return self._settings_panel.get_settings()

    def get_connected_paths(self) -> list[str]:
        return list(self._connected_paths)

    # ── Build ─────────────────────────────────────────────────────────────────

    def _build(self):
        self.configure(fg_color=BG_SIDEBAR, width=240)
        self.pack_propagate(False)

        # ── Nav : Import only ─────────────────────────────────────────────────
        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.pack(fill="x", padx=10, pady=(10, 4))
        nav.columnconfigure(0, weight=1)

        self._btn_import = ctk.CTkButton(
            nav, text="Import",
            font=FONT_SIDEBAR,
            fg_color="transparent", hover_color=SIDEBAR_HOVER,
            text_color=TEXT_SECONDARY,
            border_width=1, border_color="#2a3347",
            command=lambda: self._on_mode_changed("import"),
        )
        self._btn_import.grid(row=0, column=0, sticky="ew")

        # ── Open course CTA + settings gear ──────────────────────────────────
        open_row = ctk.CTkFrame(self, fg_color="transparent")
        open_row.pack(fill="x", padx=10, pady=(4, 8))
        open_row.columnconfigure(0, weight=1)

        ctk.CTkButton(
            open_row, text="+ Ouvrir un dossier cours",
            command=self._open_course, font=FONT_SIDEBAR,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        ctk.CTkButton(
            open_row, text="⚙", width=32,
            fg_color="transparent", hover_color=SIDEBAR_HOVER,
            font=FONT_SIDEBAR,
            command=self._open_llm_settings,
        ).grid(row=0, column=1)

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=6, pady=4)

        self._settings_panel = SettingsPanel(
            self,
            on_settings_changed=self._on_settings_changed,
        )
        self._settings_panel.pack(fill="x", side="bottom")

    # ── LLM settings ──────────────────────────────────────────────────────────

    def _open_llm_settings(self):
        if self._llm_mgr is None:
            return
        from ui.llm_settings_modal import LLMSettingsModal
        LLMSettingsModal(self, self._llm_mgr)

    # ── Course open dialog ────────────────────────────────────────────────────

    def _open_course(self):
        path = filedialog.askdirectory(title="Sélectionner un dossier cours")
        if not path:
            return
        norm = str(Path(path).resolve())
        if norm in self._connected_paths:
            mb.showinfo("Déjà ouvert", "Ce dossier cours est déjà dans la sidebar.")
            return
        if not self._fm.is_course_folder(norm):
            mb.showerror("Dossier invalide",
                         "Ce dossier ne contient pas de fichier .course-config.json")
            return
        self._connected_paths.add(norm)
        config = self._fm.load_config(norm)
        self._render_course(norm, config)
        self._scan_async(norm)

    # ── Course tree rendering ─────────────────────────────────────────────────

    def _render_course(self, course_path: str, config: dict):
        course_name = config.get("course_name", Path(course_path).name)

        header_row = ctk.CTkFrame(self._scroll, fg_color="transparent")
        header_row.pack(fill="x", padx=4, pady=(6, 0))
        header_row.columnconfigure(0, weight=1)

        toggle_label = ctk.CTkLabel(
            header_row, text=f"▾ 📁 {course_name}",
            text_color=TEXT_PRIMARY, font=FONT_SIDEBAR,
            cursor="hand2", anchor="w",
        )
        toggle_label.grid(row=0, column=0, sticky="ew")

        content_frame = ctk.CTkFrame(self._scroll, fg_color="transparent")
        content_frame.pack(fill="x", padx=(18, 0))
        self._quiz_frames[course_path] = content_frame

        def toggle(_event=None):
            if content_frame.winfo_ismapped():
                content_frame.pack_forget()
                toggle_label.configure(text=f"▸ 📁 {course_name}")
            else:
                content_frame.pack(fill="x", padx=(18, 0))
                toggle_label.configure(text=f"▾ 📁 {course_name}")

        toggle_label.bind("<Button-1>", toggle)

        def refresh():
            self._scan_cache.pop(course_path, None)
            self._scan_async(course_path)

        ctk.CTkButton(
            header_row, text="↺", width=22, height=22,
            fg_color="transparent", hover_color=SIDEBAR_HOVER,
            text_color=TEXT_DIM, font=FONT_TINY,
            command=refresh,
        ).grid(row=0, column=1, padx=(2, 0))

        ctk.CTkLabel(
            content_frame, text="Chargement...",
            text_color=TEXT_DIM, font=FONT_SMALL,
        ).pack(anchor="w", padx=4, pady=4)

    def _fill_course_content(self, frame: ctk.CTkFrame, course_path: str,
                              notes: list[dict], quizzes: list[dict]):
        print(f"[DEBUG] _fill_course_content called: notes={len(notes)} quizzes={len(quizzes)} frame={frame}")
        for w in frame.winfo_children():
            w.destroy()

        # ── Notes section ─────────────────────────────────────────────────────
        ctk.CTkLabel(
            frame, text="📝 Notes de cours",
            text_color=TEXT_DIM, font=FONT_TINY,
        ).pack(anchor="w", pady=(4, 2))

        if notes:
            for note in notes:
                ctk.CTkButton(
                    frame,
                    text=note["name"],
                    anchor="w",
                    fg_color="transparent", hover_color=SIDEBAR_HOVER,
                    text_color=TEXT_QUIZ_BTN, font=FONT_SMALL,
                    command=lambda cp=course_path, np=note["path"]: self._on_note_selected(cp, np),
                ).pack(fill="x", pady=1)
        else:
            ctk.CTkLabel(
                frame, text="Aucune note trouvée",
                text_color=TEXT_DIM, font=FONT_SMALL,
            ).pack(anchor="w", padx=4, pady=2)

        # ── Templates section ─────────────────────────────────────────────────
        ctk.CTkLabel(
            frame, text="📋 Templates",
            text_color=TEXT_DIM, font=FONT_TINY,
        ).pack(anchor="w", pady=(8, 2))

        if quizzes:
            for quiz in quizzes:
                diff = quiz["meta"].get("difficulty", "")
                icon = DIFF_ICONS.get(diff, "⚪")
                ctk.CTkButton(
                    frame,
                    text=f"{icon} {quiz['name']}",
                    anchor="w",
                    fg_color="transparent", hover_color=SIDEBAR_HOVER,
                    text_color=TEXT_QUIZ_BTN, font=FONT_SMALL,
                    command=lambda cp=course_path, qp=quiz["path"]: self._on_quiz_selected(cp, qp),
                ).pack(fill="x", pady=1)
        else:
            ctk.CTkLabel(
                frame, text="Aucun quiz trouvé",
                text_color=TEXT_DIM, font=FONT_SMALL,
            ).pack(anchor="w", padx=4, pady=2)
