from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Question:
    id: str
    question_type: str
    difficulty: str
    bloom_level: str
    topic: str
    question: str
    options: list[str]
    explanation: str
    source_ref: Optional[str] = None


@dataclass
class ShuffledQuestion:
    question: Question
    shuffled_options: list[str]
    correct_index: int


@dataclass
class Session:
    quiz_path: str
    quiz_meta: dict[str, Any]
    questions: list[ShuffledQuestion]
    answers: dict[str, int] = field(default_factory=dict)   # question_id → chosen index
    started_at: str = ""
