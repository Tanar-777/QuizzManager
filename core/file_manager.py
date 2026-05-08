import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from core.models import Question, Session


class FileManager:
    def is_course_folder(self, path: str) -> bool:
        return (Path(path) / ".course-config.json").exists()

    def load_config(self, path: str) -> dict[str, Any]:
        return json.loads((Path(path) / ".course-config.json").read_text(encoding="utf-8"))

    def scan_notes(self, course_path: str) -> list[dict]:
        cours_dir = Path(course_path) / "03_COURS"
        if not cours_dir.exists():
            return []
        return [
            {"path": str(f), "name": f.name}
            for f in sorted(cours_dir.glob("*.md"))
        ]

    def scan_quizzes(self, course_path: str) -> list[dict]:
        templates_dir = Path(course_path) / "04_EXERCICES" / "templates"
        if not templates_dir.exists():
            return []
        result = []
        for f in sorted(templates_dir.glob("*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                result.append({"path": str(f), "meta": data.get("meta", {}), "name": f.stem})
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                print(f"[QuizManager] Skipping malformed JSON: {f.name} — {e}")
            except OSError as e:
                print(f"[QuizManager] Cannot read file: {f.name} — {e}")
        return result

    def load_quiz(self, path: str) -> tuple[dict[str, Any], list[Question]]:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        meta = data.get("meta", {})
        questions = []
        for q in data.get("questions", []):
            questions.append(Question(
                id=q["id"],
                question_type=q["type"],   # JSON field is "type", stored as question_type
                difficulty=q.get("difficulty", ""),
                bloom_level=q.get("bloom_level", ""),
                topic=q.get("topic", ""),
                question=q["question"],
                options=q.get("options") or [],
                explanation=q.get("explanation", ""),
                source_ref=q.get("source_ref"),
            ))
        return meta, questions

    def save_session(self, course_path: str, session: Session, results: list[dict]) -> str:
        responses_dir = Path(course_path) / "04_EXERCICES" / "Réponses"
        responses_dir.mkdir(parents=True, exist_ok=True)
        quiz_stem = Path(session.quiz_path).stem
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        filename = f"{timestamp}_{quiz_stem}.json"
        score = sum(1 for r in results if r["correct"])
        output = {
            "quiz": Path(session.quiz_path).name,
            "date": session.started_at,
            "score": score,
            "total": len(results),
            "questions": results,
        }
        out_path = responses_dir / filename
        out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(out_path)

    def get_last_score(self, course_path: str, quiz_filename: str) -> Optional[tuple[int, int]]:
        responses_dir = Path(course_path) / "04_EXERCICES" / "Réponses"
        if not responses_dir.exists():
            return None
        stem = Path(quiz_filename).stem
        matches = sorted(responses_dir.glob(f"*_{stem}.json"), reverse=True)
        if not matches:
            return None
        data = json.loads(matches[0].read_text(encoding="utf-8"))
        return data.get("score"), data.get("total")
