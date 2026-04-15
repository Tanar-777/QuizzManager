import logging
from dataclasses import dataclass

from core.models import Question

logger = logging.getLogger("QuizManager")

KNOWN_TYPES = {"mcq", "open", "true_false"}


@dataclass
class ValidationIssue:
    level: str          # "error" | "warning"
    question_id: str | None
    message: str

    def __str__(self) -> str:
        loc = f"[{self.question_id}]" if self.question_id else "[meta]"
        return f"{self.level.upper()} {loc} {self.message}"


class QuizValidator:
    def validate(self, meta: dict, questions: list[Question]) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []

        if not questions:
            issues.append(ValidationIssue("error", None, "Le quiz ne contient aucune question."))
            self._log_all(issues)
            return issues

        for q in questions:
            if not q.id:
                issues.append(ValidationIssue("error", q.id, "Champ 'id' manquant ou vide."))

            if not q.question.strip():
                issues.append(ValidationIssue("warning", q.id, "Texte de question vide."))

            if q.question_type not in KNOWN_TYPES:
                issues.append(ValidationIssue(
                    "warning", q.id,
                    f"Type '{q.question_type}' non reconnu — affiché comme non supporté.",
                ))

            if q.question_type == "mcq":
                if len(q.options) < 2:
                    issues.append(ValidationIssue(
                        "error", q.id,
                        f"MCQ avec seulement {len(q.options)} option(s) — minimum 2 requis.",
                    ))

            if not q.explanation.strip():
                issues.append(ValidationIssue("warning", q.id, "Explication manquante."))

        self._log_all(issues)
        return issues

    @staticmethod
    def _log_all(issues: list[ValidationIssue]) -> None:
        for issue in issues:
            if issue.level == "error":
                logger.error(str(issue))
            else:
                logger.warning(str(issue))
