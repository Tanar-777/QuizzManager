import random
from datetime import datetime

from core.models import Question, Session, ShuffledQuestion


class QuizEngine:
    def prepare(
        self,
        quiz_path: str,
        meta: dict,
        questions: list[Question],
        randomize_order: bool = True,
    ) -> Session:
        qs = list(questions)
        if randomize_order:
            random.shuffle(qs)

        shuffled = []
        for q in qs:
            opts = list(q.options)
            if opts:
                random.shuffle(opts)
                # Convention: q.options[0] is always the correct answer (defined by the quiz JSON schema)
                correct_index = opts.index(q.options[0])
            else:
                correct_index = -1
            shuffled.append(ShuffledQuestion(
                question=q,
                shuffled_options=opts,
                correct_index=correct_index,
            ))

        return Session(
            quiz_path=quiz_path,
            quiz_meta=meta,
            questions=shuffled,
            answers={},
            started_at=datetime.now().isoformat(timespec="seconds"),
        )

    def evaluate(self, session: Session) -> list[dict]:
        results = []
        for sq in session.questions:
            q = sq.question
            chosen_idx = session.answers.get(q.id)
            correct = (chosen_idx is not None) and (chosen_idx == sq.correct_index)
            chosen_text = sq.shuffled_options[chosen_idx] if chosen_idx is not None else None
            expected_text = sq.shuffled_options[sq.correct_index] if sq.correct_index >= 0 else None
            results.append({
                "id": q.id,
                "topic": q.topic,
                "correct": correct,
                "chosen": chosen_text,
                "expected": expected_text,
            })
        return results
