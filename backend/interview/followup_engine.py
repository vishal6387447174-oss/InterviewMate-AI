"""Compatibility module for the explicit follow-up-engine boundary."""
from backend.ai.followup_generator import generate_followup


def determine_followup(question: dict, answer: str, evaluation: dict, seen: list[str]) -> dict | None:
    return generate_followup(question, answer, evaluation, seen)

