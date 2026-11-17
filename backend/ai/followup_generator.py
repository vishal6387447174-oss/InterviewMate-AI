"""Grounded, deterministic follow-ups used even without an AI provider."""
from __future__ import annotations

import re
from uuid import uuid4

from backend.domain import InterviewQuestion
from backend.interview.scoring import concept_present


def generate_followup(question: dict, answer: str, evaluation: dict, seen: list[str]) -> dict | None:
    if not answer.strip() or evaluation.get("score", 0) < 8:
        return None
    lower = answer.lower()
    missing = [c for c in question.get("expected_concepts", []) if not concept_present(c, answer)]
    if re.search(r"\b(reduced|improved|increased|optimized|faster|saved)\b", lower):
        text = "You described an improvement. How did you measure it, and what evidence told you the change worked?"
        concepts = ["measurement", "testing", "result"]
    elif re.search(r"\b(api|service|endpoint)\b", lower):
        text = "You mentioned an API or service. How did you handle failures, invalid input, and timeouts?"
        concepts = ["validation", "error handling", "testing"]
    elif re.search(r"\b(team|we|collaborat|group)\b", lower):
        text = "What part of that work did you personally own, and how did you coordinate it with the team?"
        concepts = ["contribution", "communication", "result"]
    elif missing:
        concept = str(missing[0])[:80]
        text = f"Could you connect your answer to {concept} and walk through one concrete example?"
        concepts = [concept, "example"]
    elif question.get("category") in {"HR", "Projects", "Resume"}:
        text = "What was the most difficult decision in that situation, and what did you learn from the result?"
        concepts = ["decision", "result", "learning"]
    else:
        text = "What limitation or trade-off would you consider if you used this approach in a real system?"
        concepts = ["trade-offs", "example"]
    normalized_seen = {re.sub(r"\W+", " ", item.lower()).strip() for item in seen}
    if re.sub(r"\W+", " ", text.lower()).strip() in normalized_seen:
        return None
    followup = {
        "id": f"followup-{uuid4()}", "question": text,
        "category": question.get("category", "Technical"), "topic": question.get("topic"),
        "difficulty": question.get("difficulty", "Intermediate"), "expected_concepts": concepts,
        "testing": ["Depth of understanding", "Specific evidence", "Reflection"],
        "framework": ["Direct answer", "Reasoning", "Concrete example", "Takeaway"],
        "hints": [
            "Return to one detail from the answer you just gave.",
            "Name your decision, how you checked it, and the result.",
            "Use only what happened: decision, reasoning, evidence, result, and learning.",
        ],
    }
    return InterviewQuestion.model_validate(followup).model_dump()

