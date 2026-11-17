"""Provider-aware answer evaluation with deterministic offline operation."""
from __future__ import annotations

from backend.ai.feedback_generator import generate_feedback
from backend.ai.provider import evaluate_with_provider, provider_name
from backend.domain import AnswerEvaluation
from backend.interview.scoring import communication_metrics, score_text


async def evaluate(question: dict, answer: str, duration_seconds: float | None = None) -> dict:
    communication = communication_metrics(answer, duration_seconds)
    try:
        provided, source = await evaluate_with_provider(question, answer)
        result = AnswerEvaluation(
            **provided.model_dump(),
            source=source,
            communication_metrics=communication,
            source_note="AI-generated coaching feedback validated by the server; review factual guidance before relying on it.",
        )
        return result.model_dump()
    except Exception as exc:
        scores, present, missing, signals = score_text(question, answer)
        strengths, improvements = generate_feedback(question, present, missing, signals)
        result = AnswerEvaluation(
            **scores,
            strengths=strengths,
            improvements=improvements,
            follow_up_question=None,
            source="offline",
            communication_metrics=communication,
            source_note=(
                "Approximate coaching feedback from a transparent keyword and structure rubric; it does not verify factual correctness."
                if provider_name() in {"offline", "none"}
                else "The configured AI service was unavailable or returned invalid data, so an approximate offline rubric was used."
            ),
        )
        return result.model_dump()

