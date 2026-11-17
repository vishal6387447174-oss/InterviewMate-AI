import asyncio

from backend.ai.answer_evaluator import evaluate
from backend.ai.followup_generator import generate_followup
from backend.ai.report_generator import generate
from backend.interview.interview_engine import create_questions, get_hint, understand_question
from backend.interview.question_bank import DIFFICULTIES, TOPICS, get_question_bank


def test_question_bank_covers_every_topic_and_difficulty():
    bank = get_question_bank()
    assert len(bank) >= 100
    for topic in TOPICS:
        for difficulty in DIFFICULTIES:
            assert any(row.get("topic") == topic and row["difficulty"] == difficulty for row in bank)
    assert {row["category"] for row in bank} >= {"HR", "Technical", "Coding", "Projects"}


def test_mode_selection_and_progressive_hints():
    base = {"role": "Frontend Developer", "difficulty": "Intermediate", "topics": ["React", "JavaScript"], "question_count": 5}
    technical = create_questions({**base, "interview_type": "Technical"})
    assert len(technical) == 5
    assert all(item["category"] == "Technical" for item in technical)
    assert all(item["topic"] in {"React", "JavaScript"} for item in technical)
    assert understand_question(technical[0])["framework"]
    assert get_hint(technical[0], 1)["has_more"] is True
    assert get_hint(technical[0], 3)["has_more"] is False


def test_resume_questions_use_only_extracted_details():
    resume = {"skills": ["Python"], "projects": ["Weather Application"], "experience": []}
    config = {"interview_type": "Resume", "role": "Python Developer", "difficulty": "Intermediate", "topics": [], "question_count": 2}
    questions = create_questions(config, resume)
    text = " ".join(item["question"] for item in questions)
    assert "Python" in text
    assert "Weather Application" in text
    assert "ten developers" not in text.lower()


def test_offline_evaluation_is_valid_and_honestly_labeled(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "offline")
    question = create_questions({"interview_type": "Technical", "role": "Python Developer", "difficulty": "Beginner", "topics": ["Python"], "question_count": 1})[0]
    result = asyncio.run(evaluate(question, "For example, I would explain the concept, test it with input, and verify the result.", 30))
    assert 0 <= result["score"] <= 100
    assert result["source"] == "offline"
    assert "does not verify factual correctness" in result["source_note"]
    assert result["communication_metrics"]["words_per_minute"] is not None
    assert result["communication_metrics"]["long_pauses"] is None


def test_followup_references_only_observed_claim_type():
    question = create_questions({"interview_type": "Technical", "role": "Backend Developer", "difficulty": "Intermediate", "topics": ["Web Development"], "question_count": 1})[0]
    followup = generate_followup(question, "I improved the endpoint response time and tested it.", {"score": 70}, [])
    assert followup
    assert "measure" in followup["question"].lower()
    assert "team of" not in followup["question"].lower()


def test_report_uses_latest_attempt_and_no_score_for_skips():
    q1 = create_questions({"interview_type": "HR", "role": "Software Engineer Intern", "difficulty": "Beginner", "topics": [], "question_count": 2})
    session = {
        "questions": q1,
        "answers": [
            {"question_id": q1[0]["id"], "attempt": 1, "evaluation": {"score": 40, **{m: 40 for m in ("technical_accuracy", "relevance", "clarity", "structure", "completeness", "communication")}}},
            {"question_id": q1[0]["id"], "attempt": 2, "evaluation": {"score": 80, **{m: 80 for m in ("technical_accuracy", "relevance", "clarity", "structure", "completeness", "communication")}}},
            {"question_id": q1[1]["id"], "attempt": 1, "evaluation": {}, "skipped": True},
        ],
        "started_at": "2026-01-01T10:00:00+00:00", "finished_at": "2026-01-01T10:10:00+00:00",
    }
    report = generate(session)
    assert report["overall_score"] == 80
    assert report["answered_questions"] == 1
    assert report["skipped_questions"] == 1
    assert report["question_reports"][0]["improvement"] == 40

