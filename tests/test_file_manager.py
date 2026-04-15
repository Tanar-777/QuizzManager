import json
import pytest
from pathlib import Path
from core.file_manager import FileManager


@pytest.fixture
def course_dir(tmp_path):
    config = {"course_name": "Test Course", "folders": {"exercices": "./04_EXERCICES"}}
    (tmp_path / ".course-config.json").write_text(json.dumps(config), encoding="utf-8")
    (tmp_path / "04_EXERCICES" / "templates").mkdir(parents=True)
    return tmp_path


@pytest.fixture
def quiz_file(course_dir):
    data = {
        "meta": {"source": "test.md", "generated": "2026-04-14", "difficulty": "hard", "question_count": 1},
        "questions": [
            {
                "id": "q_001", "type": "mcq", "difficulty": "hard", "bloom_level": "evaluate",
                "topic": "RAM", "question": "Why RAM?",
                "options": ["Volatile", "Not volatile", "Fast", "Slow"],
                "explanation": "RAM is volatile.", "source_ref": "Slide 1",
            }
        ],
    }
    f = course_dir / "04_EXERCICES" / "templates" / "test_hard_quiz.json"
    f.write_text(json.dumps(data), encoding="utf-8")
    return f


def test_is_course_folder_true(course_dir):
    assert FileManager().is_course_folder(str(course_dir)) is True


def test_is_course_folder_false(tmp_path):
    assert FileManager().is_course_folder(str(tmp_path)) is False


def test_load_config(course_dir):
    config = FileManager().load_config(str(course_dir))
    assert config["course_name"] == "Test Course"


def test_scan_quizzes_returns_one(course_dir, quiz_file):
    quizzes = FileManager().scan_quizzes(str(course_dir))
    assert len(quizzes) == 1
    assert quizzes[0]["meta"]["difficulty"] == "hard"
    assert "path" in quizzes[0]
    assert "name" in quizzes[0]


def test_scan_quizzes_empty_when_no_templates(tmp_path):
    (tmp_path / ".course-config.json").write_text("{}", encoding="utf-8")
    assert FileManager().scan_quizzes(str(tmp_path)) == []


def test_load_quiz(quiz_file):
    fm = FileManager()
    meta, questions = fm.load_quiz(str(quiz_file))
    assert meta["difficulty"] == "hard"
    assert len(questions) == 1
    assert questions[0].id == "q_001"
    assert questions[0].question_type == "mcq"   # NOTE: question_type, not type
    assert questions[0].options[0] == "Volatile"  # correct answer always first


def test_save_session_creates_file(course_dir):
    from core.models import Question, ShuffledQuestion, Session
    fm = FileManager()
    q = Question(id="q_001", question_type="mcq", difficulty="hard", bloom_level="evaluate",
                 topic="RAM", question="Why?", options=["Correct", "W1", "W2", "W3"],
                 explanation="E", source_ref=None)
    sq = ShuffledQuestion(question=q, shuffled_options=["W1", "Correct", "W2", "W3"], correct_index=1)
    session = Session(
        quiz_path=str(course_dir / "04_EXERCICES/templates/test_hard_quiz.json"),
        quiz_meta={"difficulty": "hard"}, questions=[sq],
        answers={"q_001": 1}, started_at="2026-04-14T15:00:00",
    )
    results = [{"id": "q_001", "topic": "RAM", "correct": True,
                "chosen": "Correct", "expected": "Correct"}]
    out_path = fm.save_session(str(course_dir), session, results)
    assert Path(out_path).exists()
    saved = json.loads(Path(out_path).read_text(encoding="utf-8"))
    assert saved["score"] == 1
    assert saved["total"] == 1
    assert saved["quiz"] == "test_hard_quiz.json"


def test_get_last_score_none_when_no_responses(course_dir):
    assert FileManager().get_last_score(str(course_dir), "test_hard_quiz.json") is None


def test_get_last_score_after_save(course_dir):
    from core.models import Question, ShuffledQuestion, Session
    fm = FileManager()
    q = Question(id="q_001", question_type="mcq", difficulty="hard", bloom_level="evaluate",
                 topic="RAM", question="Why?", options=["Correct", "W1", "W2", "W3"],
                 explanation="E", source_ref=None)
    sq = ShuffledQuestion(question=q, shuffled_options=["Correct", "W1", "W2", "W3"], correct_index=0)
    session = Session(
        quiz_path=str(course_dir / "04_EXERCICES/templates/test_hard_quiz.json"),
        quiz_meta={}, questions=[sq], answers={"q_001": 0}, started_at="2026-04-14T15:00:00",
    )
    results = [{"id": "q_001", "topic": "RAM", "correct": True, "chosen": "Correct", "expected": "Correct"}]
    fm.save_session(str(course_dir), session, results)
    score, total = fm.get_last_score(str(course_dir), "test_hard_quiz.json")
    assert score == 1
    assert total == 1
