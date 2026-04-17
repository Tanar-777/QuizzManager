import logging
from typing import Optional
import customtkinter as ctk

from core.config_manager import ConfigManager
from core.file_manager import FileManager
from core.llm_config import LLMConfigManager
from core.models import Question
from core.quiz_engine import QuizEngine
from core.quiz_validator import QuizValidator
from ui.quiz_view import QuizView
from ui.sidebar import Sidebar


class AppWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("QuizManager")
        self.geometry("1160x720")
        self.minsize(860, 520)

        self._fm = FileManager()
        self._engine = QuizEngine()
        self._cfg = ConfigManager()
        self._llm_cfg = LLMConfigManager(self._cfg)
        self._validator = QuizValidator()

        # Current quiz state
        self._current_course_path: Optional[str] = None
        self._current_quiz_path: Optional[str] = None
        self._current_meta: dict = {}
        self._current_questions: list[Question] = []
        self._current_issues: list = []
        self._current_session = None

        self._build()
        self._restore_config()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._sidebar = Sidebar(
            self,
            on_quiz_selected=self._on_quiz_selected,
            on_settings_changed=self._on_settings_changed,
            file_manager=self._fm,
            llm_config_manager=self._llm_cfg,
        )
        self._sidebar.grid(row=0, column=0, sticky="nsw")

        self._quiz_view = QuizView(
            self,
            on_save=self._on_save,
        )
        self._quiz_view.grid(row=0, column=1, sticky="nsew")

    # ── Config persistence ────────────────────────────────────────────────────

    def _restore_config(self):
        config = self._cfg.load()
        # Restore settings first so they're available during quiz reload
        self._sidebar.load_settings(config.get("settings", {}))
        # Restore connected courses
        for path in config.get("courses", []):
            self._sidebar.add_course(path)

    def _on_close(self):
        self._cfg.save({
            "courses": self._sidebar.get_connected_paths(),
            "settings": self._sidebar.get_settings(),
        })
        self.destroy()

    # ── Quiz loading ──────────────────────────────────────────────────────────

    def _on_quiz_selected(self, course_path: str, quiz_path: str):
        self._current_course_path = course_path
        self._current_quiz_path = quiz_path
        meta, questions = self._fm.load_quiz(quiz_path)
        self._current_meta = meta
        self._current_questions = questions
        self._current_issues = self._validator.validate(meta, questions)
        self._load_session()

    def _on_settings_changed(self, settings: dict):
        if self._current_quiz_path:
            self._load_session()

    def _load_session(self):
        settings = self._sidebar.get_settings()
        filtered = self._apply_filters(self._current_questions, settings)
        randomize = settings.get("randomize_order", True)
        correction_mode = settings.get("correction_mode", "final")

        session = self._engine.prepare(
            self._current_quiz_path,
            self._current_meta,
            filtered,
            randomize_order=randomize,
        )
        self._current_session = session

        last_score = self._fm.get_last_score(
            self._current_course_path,
            self._current_quiz_path,
        )
        self._quiz_view.load_session(
            session, last_score,
            correction_mode=correction_mode,
            issues=self._current_issues,
        )

    # ── Filtering ─────────────────────────────────────────────────────────────

    def _apply_filters(self, questions: list[Question], settings: dict) -> list[Question]:
        result = questions
        diffs = settings.get("difficulties", [])
        if diffs:
            result = [q for q in result if not q.difficulty or q.difficulty in diffs]
        types = settings.get("question_types", [])
        if types:
            result = [q for q in result if not q.question_type or q.question_type in types]
        return result

    # ── Save callback ─────────────────────────────────────────────────────────

    def _on_save(self, results: list[dict]):
        if self._current_course_path and self._current_session:
            self._fm.save_session(
                self._current_course_path,
                self._current_session,
                results,
            )
