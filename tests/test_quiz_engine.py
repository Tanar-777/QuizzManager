import random
import pytest
from core.models import Question, Session
from core.quiz_engine import QuizEngine


def make_question(id="q_001"):
    return Question(
        id=id, question_type="mcq", difficulty="hard", bloom_level="evaluate",
        topic="RAM", question="Why RAM?",
        options=["correct", "wrong1", "wrong2", "wrong3"],
        explanation="Because.", source_ref=None,
    )


def test_prepare_correct_answer_tracked():
    engine = QuizEngine()
    random.seed(0)
    session = engine.prepare("p.json", {}, [make_question()], randomize_order=False)
    sq = session.questions[0]
    assert sq.shuffled_options[sq.correct_index] == "correct"


def test_prepare_all_options_present():
    engine = QuizEngine()
    random.seed(0)
    session = engine.prepare("p.json", {}, [make_question()], randomize_order=False)
    sq = session.questions[0]
    assert set(sq.shuffled_options) == {"correct", "wrong1", "wrong2", "wrong3"}


def test_prepare_randomize_order_changes_sequence():
    questions = [make_question(f"q_{i:03d}") for i in range(10)]
    engine = QuizEngine()
    random.seed(42)
    s1 = engine.prepare("p.json", {}, questions, randomize_order=True)
    random.seed(99)
    s2 = engine.prepare("p.json", {}, questions, randomize_order=True)
    ids1 = [sq.question.id for sq in s1.questions]
    ids2 = [sq.question.id for sq in s2.questions]
    assert ids1 != ids2


def test_prepare_original_order():
    questions = [make_question(f"q_{i:03d}") for i in range(5)]
    engine = QuizEngine()
    session = engine.prepare("p.json", {}, questions, randomize_order=False)
    ids = [sq.question.id for sq in session.questions]
    assert ids == [f"q_{i:03d}" for i in range(5)]


def test_prepare_sets_started_at():
    engine = QuizEngine()
    session = engine.prepare("p.json", {}, [make_question()], randomize_order=False)
    assert session.started_at != ""


def test_evaluate_correct_answer():
    engine = QuizEngine()
    random.seed(0)
    session = engine.prepare("p.json", {}, [make_question()], randomize_order=False)
    correct_idx = session.questions[0].correct_index
    session.answers["q_001"] = correct_idx
    results = engine.evaluate(session)
    assert results[0]["correct"] is True
    assert results[0]["chosen"] == "correct"
    assert results[0]["expected"] == "correct"


def test_evaluate_wrong_answer():
    engine = QuizEngine()
    random.seed(0)
    session = engine.prepare("p.json", {}, [make_question()], randomize_order=False)
    correct_idx = session.questions[0].correct_index
    wrong_idx = (correct_idx + 1) % 4
    session.answers["q_001"] = wrong_idx
    results = engine.evaluate(session)
    assert results[0]["correct"] is False
    assert results[0]["expected"] == "correct"


def test_evaluate_unanswered_is_false():
    engine = QuizEngine()
    random.seed(0)
    session = engine.prepare("p.json", {}, [make_question()], randomize_order=False)
    # No answer set — session.answers is empty
    results = engine.evaluate(session)
    assert results[0]["correct"] is False
    assert results[0]["chosen"] is None
