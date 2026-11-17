"""Stable domain facade consumed by the FastAPI route layer."""
from backend.ai.answer_evaluator import evaluate
from backend.ai.followup_generator import generate_followup
from backend.ai.hint_generator import get_hint as hint_for_question
from backend.ai.hint_generator import understand_question as explain_question
from backend.ai.question_generator import generate_questions
from backend.ai.report_generator import generate


def create_questions(config: dict, resume: dict | None = None) -> list[dict]:
    return generate_questions(config, resume)


async def evaluate_answer(question: dict, answer: str, duration_seconds: float | None = None, history: list | None = None) -> dict:
    return await evaluate(question, answer, duration_seconds)


def make_followup(question: dict, answer: str, evaluation: dict, seen: list[str]) -> dict | None:
    return generate_followup(question, answer, evaluation, seen)


def understand_question(question: dict) -> dict:
    return explain_question(question)


def get_hint(question: dict, level: int) -> dict:
    return hint_for_question(question, level)


def generate_report(session: dict) -> dict:
    return generate(session)

