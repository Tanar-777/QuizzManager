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
        llm_config_manager: LLMConfigManager,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self._on_quiz_selected = on_quiz_selected
        self._on_settings_changed = on_settings_changed
        self._fm = file_manager
        self._llm_mgr = llm_config_manager
        self._connected_paths: set[str] = set()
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
        quizzes = self._fm.scan_quizzes(norm)
        self._connected_paths.add(norm)
        self._render_course(norm, config, quizzes)
        return True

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

        # Header row: course button + gear icon
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(12, 8))
        header.columnconfigure(0, weight=1)

        ctk.CTkButton(
            header, text="+ Ouvrir un dossier cours",
            command=self._open_course, font=FONT_SIDEBAR,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        ctk.CTkButton(
            header, text="⚙", width=32,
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
        quizzes = self._fm.scan_quizzes(norm)
        self._render_course(norm, config, quizzes)

    # ── Course tree rendering ─────────────────────────────────────────────────

    def _render_course(self, course_path: str, config: dict, quizzes: list[dict]):
        course_name = config.get("course_name", Path(course_path).name)

        toggle_label = ctk.CTkLabel(
            self._scroll, text=f"▾ 📁 {course_name}",
            text_color=TEXT_PRIMARY, font=FONT_SIDEBAR,
            cursor="hand2", anchor="w",
        )
        toggle_label.pack(fill="x", padx=4, pady=(6, 0))

        quiz_list_frame = ctk.CTkFrame(self._scroll, fg_color="transparent")
        quiz_list_frame.pack(fill="x", padx=(18, 0))

        def toggle(_event=None):
            if quiz_list_frame.winfo_ismapped():
                quiz_list_frame.pack_forget()
                toggle_label.configure(text=f"▸ 📁 {course_name}")
            else:
                quiz_list_frame.pack(fill="x", padx=(18, 0))
                toggle_label.configure(text=f"▾ 📁 {course_name}")

        toggle_label.bind("<Button-1>", toggle)

        if not quizzes:
            ctk.CTkLabel(
                quiz_list_frame, text="Aucun quiz trouvé",
                text_color=TEXT_DIM, font=FONT_SMALL,
            ).pack(anchor="w", padx=4, pady=4)
            return

        ctk.CTkLabel(
            quiz_list_frame, text="Templates",
            text_color=TEXT_DIM, font=FONT_TINY,
        ).pack(anchor="w", pady=(4, 2))

        for quiz in quizzes:
            diff = quiz["meta"].get("difficulty", "")
            icon = DIFF_ICONS.get(diff, "⚪")
            ctk.CTkButton(
                quiz_list_frame,
                text=f"{icon} {quiz['name']}",
                anchor="w",
                fg_color="transparent", hover_color=SIDEBAR_HOVER,
                text_color=TEXT_QUIZ_BTN, font=FONT_SMALL,
                command=lambda cp=course_path, qp=quiz["path"]: self._on_quiz_selected(cp, qp),
            ).pack(fill="x", pady=1)
