"""Question selection and resume-grounded prompt generation."""
from __future__ import annotations

import re
from uuid import uuid4

from backend.domain import InterviewQuestion
from backend.interview.question_bank import ROLE_TOPICS, get_question_bank


def _pick(rows: list[dict], count: int, used: set[str]) -> list[dict]:
    output = []
    for row in rows:
        if row["id"] not in used:
            used.add(row["id"])
            output.append(dict(row))
            if len(output) >= count:
                break
    return output


def _resume_questions(resume: dict, difficulty: str, limit: int) -> list[dict]:
    questions: list[dict] = []
    skills = [str(item).strip()[:80] for item in resume.get("skills", []) if str(item).strip()][:5]
    projects = [re.sub(r"\s+", " ", str(item)).strip()[:180] for item in resume.get("projects", []) if str(item).strip()][:3]
    experiences = [re.sub(r"\s+", " ", str(item)).strip()[:180] for item in resume.get("experience", []) if str(item).strip()][:2]
    for skill in skills:
        questions.append({
            "id": f"resume-{uuid4()}", "question": f"Your resume lists {skill}. Where have you used it, and what did you personally build or improve?",
            "category": "Resume", "topic": skill, "difficulty": difficulty,
            "expected_concepts": ["contribution", "example", "result"],
            "testing": ["Depth behind a listed skill", "Personal contribution", "Clear evidence"],
            "framework": ["Context", "What you did", "Why you chose it", "Outcome", "Learning"],
            "hints": [
                f"Choose one real situation in which you used {skill}.",
                "Focus on the problem, your specific action, and one decision you made.",
                "Use: context, your contribution, technical choice, outcome, and learning. Only include results you can support.",
            ],
        })
    for project in projects:
        questions.append({
            "id": f"resume-{uuid4()}", "question": f"Your resume mentions “{project}”. What problem did this work solve, and what was your personal contribution?",
            "category": "Projects", "topic": "Projects", "difficulty": difficulty,
            "expected_concepts": ["problem", "contribution", "technology", "result"],
            "testing": ["Ownership", "Project reasoning", "Ability to explain outcomes"],
            "framework": ["Problem", "Your role", "Approach and technology", "Challenge", "Result", "Learning"],
            "hints": [
                "Start with the user or technical problem, in one sentence.",
                "Separate your own decisions and implementation from the team’s work.",
                "Explain the problem, your role, a technical choice, one challenge, the outcome, and what you learned.",
            ],
        })
    for experience in experiences:
        questions.append({
            "id": f"resume-{uuid4()}", "question": f"Please expand on this resume item: “{experience}”. What was expected of you, and how did you approach it?",
            "category": "Resume", "topic": "Experience", "difficulty": difficulty,
            "expected_concepts": ["situation", "contribution", "result", "learning"],
            "testing": ["Specificity", "Ownership", "Reflection"],
            "framework": ["Situation", "Task", "Action", "Result", "Reflection"],
            "hints": ["Choose one responsibility from that item.", "Clarify what you personally did and why.", "Use STAR, then add what you learned. Do not invent a measurement."],
        })
    return [InterviewQuestion.model_validate(q).model_dump() for q in questions[:limit]]


def generate_questions(config: dict, resume: dict | None = None) -> list[dict]:
    bank = get_question_bank()
    difficulty = config.get("difficulty", "Intermediate")
    requested = max(1, min(int(config.get("question_count", 5)), 20))
    mode = config.get("interview_type", "Full Mock")
    topics = [topic for topic in config.get("topics", []) if topic]
    if not topics:
        topics = ROLE_TOPICS.get(config.get("role"), ROLE_TOPICS["Software Engineer Intern"])
    used: set[str] = set()
    result: list[dict] = []

    exact = [q for q in bank if q["difficulty"] == difficulty]
    hr = [q for q in exact if q["category"] == "HR"]
    technical = [q for q in exact if q["category"] == "Technical" and q.get("topic") in topics]
    coding = [q for q in exact if q["category"] == "Coding"]
    projects = [q for q in exact if q["category"] == "Projects"]
    grounded = _resume_questions(resume or {}, difficulty, requested) if resume else []

    if mode == "HR":
        result += _pick(hr, requested, used)
    elif mode == "Technical":
        result += _pick(technical, requested, used)
    elif mode == "Coding":
        result += _pick(coding, requested, used)
    elif mode == "Resume":
        result += _pick(grounded, requested, used)
    else:
        pools = [hr, grounded or projects, technical, coding, projects]
        cursor = 0
        while len(result) < requested and any(pools):
            pool = pools[cursor % len(pools)]
            choice = _pick(pool, 1, used)
            result += choice
            if not choice:
                pools.remove(pool)
                if not pools:
                    break
                cursor %= len(pools)
            else:
                cursor += 1

    # Fill a sparse selection using the same mode/difficulty before broad fallback.
    category = {"HR": "HR", "Technical": "Technical", "Coding": "Coding"}.get(mode)
    fallback = [q for q in exact if (not category or q["category"] == category)] + exact + bank
    result += _pick(fallback, requested - len(result), used)
    return result[:requested]

