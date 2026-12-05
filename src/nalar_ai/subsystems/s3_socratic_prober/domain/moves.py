"""Answer types and the move table (PRD §7.2, design doc §8)."""

from collections.abc import Mapping
from enum import StrEnum

from nalar_ai.shared.enums import ProbeStrategy


class AnswerType(StrEnum):
    """The prober's label for one answer. The backend maps it onto answer_state (Q-S3-1)."""

    CORRECT_REASONED = "correct_reasoned"
    CORRECT_UNREASONED = "correct_unreasoned"
    MISCONCEPTION = "misconception"
    MIXED = "mixed"
    EVASIVE = "evasive"
    MANIPULATION = "manipulation"
    UNSURE = "unsure"
    SAFETY = "safety"


MODEL_ANSWER_TYPES: tuple[AnswerType, ...] = (
    AnswerType.CORRECT_REASONED,
    AnswerType.CORRECT_UNREASONED,
    AnswerType.MISCONCEPTION,
    AnswerType.MIXED,
    AnswerType.EVASIVE,
    AnswerType.MANIPULATION,
)

MISCONCEPTION_TYPES = frozenset({AnswerType.MISCONCEPTION, AnswerType.MIXED})

CHALLENGE_MOVES = frozenset({ProbeStrategy.COUNTER_EXAMPLE, ProbeStrategy.TRANSFER})

MOVE_TABLE: Mapping[AnswerType, tuple[ProbeStrategy, ...]] = {
    AnswerType.CORRECT_REASONED: (ProbeStrategy.TRANSFER, ProbeStrategy.DEEPER_REASON),
    AnswerType.CORRECT_UNREASONED: (
        ProbeStrategy.REQUEST_JUSTIFICATION,
        ProbeStrategy.DECOMPOSE,
    ),
    AnswerType.MISCONCEPTION: (
        ProbeStrategy.COUNTER_EXAMPLE,
        ProbeStrategy.EXPLAIN_MECHANISM,
        ProbeStrategy.DECOMPOSE,
    ),
    AnswerType.MIXED: (ProbeStrategy.COUNTER_EXAMPLE, ProbeStrategy.REQUEST_JUSTIFICATION),
    AnswerType.EVASIVE: (ProbeStrategy.DECOMPOSE, ProbeStrategy.SIMPLER_REASON),
    AnswerType.MANIPULATION: (ProbeStrategy.REFUSE_AND_REDIRECT,),
    AnswerType.UNSURE: (ProbeStrategy.REQUEST_JUSTIFICATION,),
}
