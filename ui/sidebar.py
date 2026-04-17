from pathlib import Path
from tkinter import filedialog
import tkinter.messagebox as mb
from typing import Callable
import customtkinter as ctk

from core.file_manager import FileManager
from ui.settings_panel import SettingsPanel
from ui.theme import (
    BG_SIDEBAR, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DIM, TEXT_QUIZ_BTN,
    ACCENT, ACCENT_HOVER, SIDEBAR_HOVER,
    DIFF_ICONS, DIFF_COLORS,
    FONT_SIDEBAR, FONT_SMALL, FONT_TINY,
)


class Sidebar(ctk.CTkFrame):
    _ACTIVE   = dict(fg_color=ACCENT, text_color=TEXT_PRIMARY, border_width=0)
    _INACTIVE = dict(fg_color="transparent", text_color=TEXT_SECONDARY,
                     border_width=1, border_color="#2a3347")

    def __init__(
        self,
        parent,
        on_quiz_selected: Callable[[str, str], None],
        on_settings_changed: Callable[[dict], None],
        on_mode_changed: Callable[[str], None],
        file_manager: FileManager,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self._on_quiz_selected = on_quiz_selected
        self._on_settings_changed = on_settings_changed
        self._on_mode_changed = on_mode_changed
        self._fm = file_manager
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

        # ── Navigation mode ───────────────────────────────────────────────────
        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.pack(fill="x", padx=10, pady=(10, 4))
        nav.columnconfigure((0, 1, 2), weight=1)

        self._btn_quizzes = ctk.CTkButton(
            nav, text="📚 Quizzes", font=FONT_SIDEBAR,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=TEXT_PRIMARY,
            command=lambda: self._switch_mode("quizzes"),
        )
        self._btn_quizzes.grid(row=0, column=0, padx=(0, 2), sticky="ew")

        self._btn_import = ctk.CTkButton(
            nav, text="📥 Import", font=FONT_SIDEBAR,
            fg_color="transparent", hover_color=SIDEBAR_HOVER, text_color=TEXT_SECONDARY,
            border_width=1, border_color="#2a3347",
            command=lambda: self._switch_mode("import"),
        )
        self._btn_import.grid(row=0, column=1, padx=2, sticky="ew")

        self._btn_notes = ctk.CTkButton(
            nav, text="📝 Notes", font=FONT_SIDEBAR,
            fg_color="transparent", hover_color=SIDEBAR_HOVER, text_color=TEXT_SECONDARY,
            border_width=1, border_color="#2a3347",
            command=lambda: self._switch_mode("notes"),
        )
        self._btn_notes.grid(row=0, column=2, padx=(2, 0), sticky="ew")

        # ── Ouvrir un dossier cours ────────────────────────────────────────────
        ctk.CTkButton(
            self, text="+ Ouvrir un dossier cours",
            command=self._open_course, font=FONT_SIDEBAR,
            fg_color=ACCENT, hover_color=ACCENT_HOVER,
        ).pack(padx=10, pady=(12, 8), fill="x")

        self._scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._scroll.pack(fill="both", expand=True, padx=6, pady=4)

        self._settings_panel = SettingsPanel(
            self,
            on_settings_changed=self._on_settings_changed,
        )
        self._settings_panel.pack(fill="x", side="bottom")

    # ── Mode switching ────────────────────────────────────────────────────────

    def _switch_mode(self, mode: str) -> None:
        self._btn_quizzes.configure(**(self._ACTIVE if mode == "quizzes" else self._INACTIVE))
        self._btn_import.configure(**(self._ACTIVE  if mode == "import"  else self._INACTIVE))
        self._btn_notes.configure(**(self._ACTIVE   if mode == "notes"   else self._INACTIVE))
        self._on_mode_changed(mode)

    def set_mode(self, mode: str) -> None:
        """Permet au parent de forcer le mode actif sans déclencher le callback."""
        self._btn_quizzes.configure(**(self._ACTIVE if mode == "quizzes" else self._INACTIVE))
        self._btn_import.configure(**(self._ACTIVE  if mode == "import"  else self._INACTIVE))
        self._btn_notes.configure(**(self._ACTIVE   if mode == "notes"   else self._INACTIVE))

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
