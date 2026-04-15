from core.models import Question, ShuffledQuestion, Session


def test_question_fields():
    q = Question(
        id="q_001",
        question_type="mcq",
        difficulty="hard",
        bloom_level="evaluate",
        topic="RAM et forensique",
        question="Pourquoi la RAM?",
        options=["Volatile", "Non volatile", "Rapide", "Lente"],
        explanation="La RAM est volatile.",
        source_ref="Slide 1",
    )
    assert q.id == "q_001"
    assert q.options[0] == "Volatile"
    assert q.source_ref == "Slide 1"


def test_question_optional_source_ref():
    q = Question(
        id="q_002", question_type="open", difficulty="easy", bloom_level="remember",
        topic="Basics", question="What?", options=[],
        explanation="Because.", source_ref=None,
    )
    assert q.source_ref is None


def test_shuffled_question_fields():
    q = Question(id="q_001", question_type="mcq", difficulty="hard", bloom_level="evaluate",
                 topic="T", question="Q?", options=["correct", "w1", "w2", "w3"],
                 explanation="E", source_ref=None)
    sq = ShuffledQuestion(
        question=q,
        shuffled_options=["w1", "correct", "w2", "w3"],
        correct_index=1,
    )
    assert sq.shuffled_options[sq.correct_index] == "correct"


def test_session_defaults():
    q = Question(id="q_001", question_type="mcq", difficulty="hard", bloom_level="evaluate",
                 topic="T", question="Q?", options=["correct", "w1", "w2", "w3"],
                 explanation="E", source_ref=None)
    sq = ShuffledQuestion(question=q, shuffled_options=["w1", "correct", "w2", "w3"], correct_index=1)
    session = Session(quiz_path="path.json", quiz_meta={}, questions=[sq])
    assert session.answers == {}
    assert session.started_at == ""
