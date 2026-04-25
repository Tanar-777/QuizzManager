import threading
from typing import Optional
import customtkinter as ctk

from core.config_manager import ConfigManager
from core.file_manager import FileManager
from core.llm_config import LLMConfigManager
from core.models import Question
from core.prompt_manager import PromptManager
from core.quiz_engine import QuizEngine
from core.quiz_validator import QuizValidator
from core.llm_client import make_claude_fn, make_multi_turn_fn
from ui.import_view import ImportView
from ui.notes_view import NotesView
from ui.quiz_view import QuizView
from ui import theme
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
        self._validator = QuizValidator()
        self._llm_cfg = LLMConfigManager(self._cfg)
        self._prompt_mgr = PromptManager()

        _startup_cfg = self._cfg.load()
        theme.apply_theme(_startup_cfg["settings"].get("theme", "blue_night"))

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
            on_note_selected=self._on_note_selected,
            on_settings_changed=self._on_settings_changed,
            file_manager=self._fm,
            on_mode_changed=self._on_mode_changed,
            llm_config_manager=self._llm_cfg,
        )
        self._sidebar.grid(row=0, column=0, sticky="nsw")

        self._quiz_view = QuizView(
            self,
            on_save=self._on_save,
        )
        self._quiz_view.grid(row=0, column=1, sticky="nsew")

        self._import_view = ImportView(
            self,
            get_courses=self._sidebar.get_connected_paths,
            get_claude_fn=self._get_claude_fn,
            get_synthesis_prompt=self._get_synthesis_prompt,
        )
        self._import_view.grid(row=0, column=1, sticky="nsew")
        self._import_view.grid_remove()

        self._notes_view = NotesView(
            self,
            get_claude_fn=self._get_claude_fn,
            get_all_md_paths=self._get_all_md_paths,
            get_multi_turn_fn=self._get_multi_turn_fn,
            get_system_prompt=self._get_notes_system_prompt,
        )
        self._notes_view.grid(row=0, column=1, sticky="nsew")
        self._notes_view.grid_remove()

        # Default view on startup
        self._quiz_view.grid()

    # ── Config persistence ────────────────────────────────────────────────────

    def _restore_config(self):
        config = self._cfg.load()
        # Restore settings first so they're available during quiz reload
        self._sidebar.load_settings(config.get("settings", {}))
        # Restore connected courses
        for path in config.get("courses", []):
            self._sidebar.add_course(path)

    def _on_close(self):
        existing = self._cfg.load()
        settings = self._sidebar.get_settings()
        settings["theme"] = existing["settings"].get("theme", "blue_night")
        self._cfg.save({
            "courses": self._sidebar.get_connected_paths(),
            "settings": settings,
        })
        self.destroy()

    # ── Quiz loading ──────────────────────────────────────────────────────────

    def _on_note_selected(self, course_path: str, note_path: str) -> None:
        self._current_course_path = course_path
        self._import_view.grid_remove()
        self._quiz_view.grid_remove()
        self._notes_view.grid()
        self._notes_view.open_file(note_path)

    def _on_quiz_selected(self, course_path: str, quiz_path: str):
        self._import_view.grid_remove()
        self._notes_view.grid_remove()
        self._quiz_view.grid()
        self._current_course_path = course_path
        self._current_quiz_path = quiz_path
        self._quiz_view.show_loading()
        threading.Thread(
            target=self._load_quiz_bg,
            args=(course_path, quiz_path),
            daemon=True,
        ).start()

    def _load_quiz_bg(self, course_path: str, quiz_path: str) -> None:
        try:
            meta, questions = self._fm.load_quiz(quiz_path)
            issues = self._validator.validate(meta, questions)
            last_score = self._fm.get_last_score(course_path, quiz_path)
        except Exception as e:
            self.after(0, lambda: self._quiz_view.show_error(str(e)))
            return
        self.after(0, lambda: self._on_quiz_data_ready(
            course_path, quiz_path, meta, questions, issues, last_score
        ))

    def _on_quiz_data_ready(
        self,
        course_path: str,
        quiz_path: str,
        meta: dict,
        questions: list,
        issues: list,
        last_score,
    ) -> None:
        self._current_course_path = course_path
        self._current_quiz_path = quiz_path
        self._current_meta = meta
        self._current_questions = questions
        self._current_issues = issues
        self._load_session(last_score=last_score)

    def _on_settings_changed(self, settings: dict):
        if self._current_quiz_path:
            self._load_session()

    def _load_session(self, last_score=None) -> None:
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

        if last_score is None:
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

    # ── Mode switching ────────────────────────────────────────────────────────

    def _on_mode_changed(self, mode: str) -> None:
        self._import_view.grid_remove()
        self._quiz_view.grid_remove()
        self._notes_view.grid_remove()
        if mode == "import":
            self._import_view.grid()
            self._import_view.refresh_courses()
        else:
            self._quiz_view.grid()

    # ── LLM helpers ───────────────────────────────────────────────────────────

    def _get_claude_fn(self):
        cfg = self._llm_cfg.load()
        api_key = self._llm_cfg.get_api_key(cfg.provider)
        if not api_key:
            return None
        return make_claude_fn(cfg, api_key)

    def _get_multi_turn_fn(self):
        cfg = self._llm_cfg.load()
        api_key = self._llm_cfg.get_api_key(cfg.provider)
        if not api_key:
            return None
        return make_multi_turn_fn(cfg, api_key)

    def _get_notes_system_prompt(self) -> str:
        try:
            return self._prompt_mgr.load("Assistant notes")
        except Exception:
            return ""

    def _get_synthesis_prompt(self) -> str:
        try:
            return self._prompt_mgr.load("Synthèse slides")
        except Exception:
            return ""

    def _get_all_md_paths(self) -> list:
        from pathlib import Path
        if not self._current_course_path:
            return []
        cours_dir = Path(self._current_course_path) / "03_COURS"
        if not cours_dir.exists():
            return []
        return sorted(cours_dir.glob("*.md"))
