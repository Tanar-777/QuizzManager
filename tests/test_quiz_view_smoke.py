"""
Smoke tests for QuizView + renderers.

Tests run with a real Tk root (headless-friendly on Windows).
The event loop is pumped manually with root.update() so after() callbacks fire.
"""
import tkinter as tk
import customtkinter as ctk
import pytest

from core.models import Question, ShuffledQuestion, Session
from ui.quiz_view import QuizView
from ui.renderers.mcq_renderer import MCQRenderer
from ui.renderers.open_renderer import OpenRenderer


# ── Helpers ────────────────────────────────────────────────────────────────────

def make_mcq(qid="q1", n_options=4):
    options = [f"Option {chr(65+i)}" for i in range(n_options)]
    return Question(
        id=qid, question_type="mcq", difficulty="medium",
        bloom_level="understand", topic="Test topic",
        question=f"Question {qid}?",
        options=options, explanation="Because of X.",
    )


def make_open(qid="o1"):
    return Question(
        id=qid, question_type="open", difficulty="easy",
        bloom_level="remember", topic="Open topic",
        question=f"Explain {qid}.",
        options=["Expected answer"], explanation="Explanation text.",
    )


def make_sq(q: Question, correct_idx: int = 0) -> ShuffledQuestion:
    return ShuffledQuestion(
        question=q,
        shuffled_options=q.options[:],
        correct_index=correct_idx,
    )


def make_session(questions, path="test_quiz.json"):
    sqs = [make_sq(q) for q in questions]
    return Session(
        quiz_path=path,
        quiz_meta={"question_count": len(questions), "difficulty": "mixed", "generated": ""},
        questions=sqs,
    )


def pump(root, ms=2000):
    """Pump the Tk event loop for up to `ms` milliseconds."""
    import time
    deadline = time.time() + ms / 1000
    while time.time() < deadline:
        root.update()


def wait_for_render(root, view, timeout_ms=5000):
    """Pump until all cards are rendered (render_job is None and queue empty)."""
    import time
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        root.update()
        if view._render_job is None and not view._render_queue:
            return True
    return False


# ── Fixtures ───────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def root():
    ctk.set_appearance_mode("dark")
    r = ctk.CTk()
    r.geometry("900x700")
    r.update()
    yield r
    r.destroy()


# ── MCQRenderer ────────────────────────────────────────────────────────────────

class TestMCQRenderer:
    def setup_method(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.frame = ctk.CTkFrame(self.root)
        self.frame.pack()

    def teardown_method(self):
        self.root.destroy()

    def test_render_returns_frame(self):
        r = MCQRenderer()
        sq = make_sq(make_mcq())
        card = r.render(self.frame, sq)
        assert isinstance(card, ctk.CTkFrame)

    def test_no_answer_initially(self):
        r = MCQRenderer()
        sq = make_sq(make_mcq())
        r.render(self.frame, sq)
        assert r.get_answer() is None

    def test_select_sets_answer(self):
        r = MCQRenderer()
        sq = make_sq(make_mcq())
        r.render(self.frame, sq)
        r._handle_select(2)
        assert r.get_answer() == 2

    def test_select_fires_callback(self):
        received = []
        r = MCQRenderer()
        sq = make_sq(make_mcq())
        r.render(self.frame, sq, on_answered=received.append)
        r._handle_select(1)
        assert received == [1]

    def test_callback_fires_only_once(self):
        received = []
        r = MCQRenderer()
        sq = make_sq(make_mcq())
        r.render(self.frame, sq, on_answered=received.append)
        r._handle_select(0)
        r._handle_select(1)  # second click ignored
        assert len(received) == 1

    def test_show_correction_correct(self):
        r = MCQRenderer()
        sq = make_sq(make_mcq(), correct_idx=0)
        r.render(self.frame, sq)
        r._handle_select(0)
        r.show_correction(0)
        row, indicator, text_lbl = r._option_rows[0]
        from ui.theme import CORRECT_BG, CORRECT_TEXT
        assert row.cget("bg") == CORRECT_BG
        assert indicator.cget("fg") == CORRECT_TEXT
        assert "✓" in text_lbl.cget("text")

    def test_show_correction_wrong(self):
        r = MCQRenderer()
        sq = make_sq(make_mcq(), correct_idx=0)
        r.render(self.frame, sq)
        r._handle_select(1)  # wrong answer
        r.show_correction(0)
        correct_row, _, correct_lbl = r._option_rows[0]
        wrong_row, _, wrong_lbl = r._option_rows[1]
        from ui.theme import CORRECT_BG, WRONG_BG
        assert correct_row.cget("bg") == CORRECT_BG
        assert wrong_row.cget("bg") == WRONG_BG

    def test_option_count_matches(self):
        r = MCQRenderer()
        sq = make_sq(make_mcq(n_options=3))
        r.render(self.frame, sq)
        assert len(r._option_rows) == 3

    def test_four_options(self):
        r = MCQRenderer()
        sq = make_sq(make_mcq(n_options=4))
        r.render(self.frame, sq)
        assert len(r._option_rows) == 4


# ── OpenRenderer ───────────────────────────────────────────────────────────────

class TestOpenRenderer:
    def setup_method(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.frame = ctk.CTkFrame(self.root)
        self.frame.pack()

    def teardown_method(self):
        self.root.destroy()

    def test_render_returns_frame(self):
        r = OpenRenderer()
        sq = make_sq(make_open())
        card = r.render(self.frame, sq)
        assert isinstance(card, ctk.CTkFrame)

    def test_get_answer_returns_none(self):
        r = OpenRenderer()
        sq = make_sq(make_open())
        r.render(self.frame, sq)
        assert r.get_answer() is None

    def test_get_text_answer_empty_initially(self):
        r = OpenRenderer()
        sq = make_sq(make_open())
        r.render(self.frame, sq)
        assert r.get_text_answer() == ""

    def test_get_text_answer_after_insert(self):
        r = OpenRenderer()
        sq = make_sq(make_open())
        r.render(self.frame, sq)
        r._textbox.insert("1.0", "My answer")
        assert r.get_text_answer() == "My answer"

    def test_show_correction_disables_textbox(self):
        r = OpenRenderer()
        sq = make_sq(make_open())
        r.render(self.frame, sq)
        r.show_correction()
        # CTkTextbox stores state on internal tk.Text widget
        assert r._textbox._textbox.cget("state") == "disabled"

    def test_validate_fires_callback(self):
        received = []
        r = OpenRenderer()
        sq = make_sq(make_open())
        r.render(self.frame, sq, on_answered=received.append)
        r._handle_validate()
        assert len(received) == 1

    def test_validate_fires_only_once(self):
        received = []
        r = OpenRenderer()
        sq = make_sq(make_open())
        r.render(self.frame, sq, on_answered=received.append)
        r._handle_validate()
        r._handle_validate()
        assert len(received) == 1


# ── QuizView ───────────────────────────────────────────────────────────────────

class TestQuizView:
    def setup_method(self):
        self.root = tk.Tk()
        self.root.geometry("900x700")
        self.saved = []
        self.view = QuizView(self.root, on_save=self.saved.append)
        self.view.pack(fill="both", expand=True)
        self.root.update()

    def teardown_method(self):
        self.root.destroy()

    def _pump(self, ms=3000):
        import time
        deadline = time.time() + ms / 1000
        while time.time() < deadline:
            self.root.update()
            if self.view._render_job is None and not self.view._render_queue:
                break

    def test_initial_state_shows_placeholder(self):
        # Loading frame visible, scroll frame not yet gridded
        assert self.view._loading_frame.winfo_ismapped()

    def test_show_loading_clears_cards(self):
        session = make_session([make_mcq("q1")])
        self.view.load_session(session, None)
        self.view.show_loading()
        assert self.view._cards == []
        assert self.view._render_queue == []

    def test_load_session_renders_all_cards(self):
        questions = [make_mcq(f"q{i}") for i in range(20)]
        session = make_session(questions)
        self.view.load_session(session, None)
        self._pump(4000)
        assert len(self.view._cards) == 20

    def test_last_card_is_rendered(self):
        """Regression: last questions must be in _cards."""
        questions = [make_mcq(f"q{i}") for i in range(30)]
        session = make_session(questions)
        self.view.load_session(session, None)
        self._pump(5000)
        ids_rendered = [sq.question.id for sq, _ in self.view._cards]
        assert "q29" in ids_rendered, f"Last card missing. Rendered: {ids_rendered[-3:]}"

    def test_scroll_frame_visible_after_render(self):
        session = make_session([make_mcq("q1"), make_mcq("q2")])
        self.view.load_session(session, None)
        self._pump(3000)
        assert self.view._scroll_frame.winfo_ismapped(), "Scroll frame not visible after render"
        assert not self.view._loading_frame.winfo_ismapped(), "Loading frame still visible after render"

    def test_do_correction_final_mode(self):
        q1 = make_mcq("q1")
        session = make_session([q1])
        self.view.load_session(session, None, correction_mode="final")
        self._pump(2000)

        # Select correct answer on first card
        sq, renderer = self.view._cards[0]
        renderer._handle_select(sq.correct_index)
        self.view._do_correction()

        assert len(self.saved) == 1
        results = self.saved[0]
        assert results[0]["correct"] is True

    def test_do_correction_wrong_answer(self):
        q1 = make_mcq("q1")
        session = make_session([q1])
        self.view.load_session(session, None, correction_mode="final")
        self._pump(2000)

        sq, renderer = self.view._cards[0]
        wrong_idx = (sq.correct_index + 1) % len(sq.shuffled_options)
        renderer._handle_select(wrong_idx)
        self.view._do_correction()

        results = self.saved[0]
        assert results[0]["correct"] is False

    def test_do_correction_no_answer_selected(self):
        q1 = make_mcq("q1")
        session = make_session([q1])
        self.view.load_session(session, None, correction_mode="final")
        self._pump(2000)
        self.view._do_correction()  # no answer selected
        results = self.saved[0]
        assert results[0]["correct"] is False
        assert results[0]["chosen"] is None

    def test_score_display_after_correction(self):
        questions = [make_mcq(f"q{i}") for i in range(5)]
        session = make_session(questions)
        self.view.load_session(session, None)
        self._pump(3000)

        for sq, renderer in self.view._cards:
            renderer._handle_select(sq.correct_index)
        self.view._do_correction()

        # Button should be disabled and show "Corrigé"
        assert self.view._correct_btn.cget("state") == "disabled"

    def test_direct_mode_auto_corrects_when_all_answered(self):
        questions = [make_mcq("q1"), make_mcq("q2")]
        session = make_session(questions)
        self.view.load_session(session, None, correction_mode="direct")
        self._pump(2000)

        for sq, renderer in self.view._cards:
            renderer._handle_select(sq.correct_index)

        self.root.update()
        assert len(self.saved) == 1, "Direct mode should auto-save when all answered"

    def test_open_question_result_in_correction(self):
        o1 = make_open("o1")
        session = make_session([o1])
        self.view.load_session(session, None)
        self._pump(2000)

        sq, renderer = self.view._cards[0]
        renderer._textbox.insert("1.0", "my open answer")
        self.view._do_correction()

        results = self.saved[0]
        assert results[0]["correct"] is None
        assert results[0]["chosen"] == "my open answer"

    def test_reload_clears_previous_cards(self):
        session1 = make_session([make_mcq("a1"), make_mcq("a2")])
        self.view.load_session(session1, None)
        self._pump(2000)
        assert len(self.view._cards) == 2

        session2 = make_session([make_mcq("b1")])
        self.view.load_session(session2, None)
        self._pump(2000)
        assert len(self.view._cards) == 1
        assert self.view._cards[0][0].question.id == "b1"

    def test_large_quiz_all_cards_present(self):
        """100 questions — none should be missing."""
        questions = [make_mcq(f"q{i}") for i in range(100)]
        session = make_session(questions)
        self.view.load_session(session, None)
        self._pump(8000)

        assert len(self.view._cards) == 100, (
            f"Expected 100 cards, got {len(self.view._cards)}"
        )
        ids = {sq.question.id for sq, _ in self.view._cards}
        assert "q99" in ids, "Last card q99 missing"
