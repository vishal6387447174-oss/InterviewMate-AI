"""Reports and personalized seven-day plans derived from recorded evaluations."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime

METRICS = ("technical_accuracy", "relevance", "clarity", "structure", "completeness", "communication")


def _average(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def generate(session: dict) -> dict:
    questions = {q["id"]: q for q in session.get("questions", [])}
    grouped: dict[str, list[dict]] = defaultdict(list)
    for answer in session.get("answers", []):
        grouped[answer.get("question_id", "")].append(answer)
    latest = [attempts[-1] for attempts in grouped.values() if attempts and not attempts[-1].get("skipped") and attempts[-1].get("evaluation")]
    metric_values = {metric: [float(a["evaluation"][metric]) for a in latest if isinstance(a["evaluation"].get(metric), (int, float))] for metric in METRICS}
    metrics = {metric: _average(values) for metric, values in metric_values.items()}
    overall = _average([float(a["evaluation"]["score"]) for a in latest if isinstance(a["evaluation"].get("score"), (int, float))])
    topic_values: dict[str, list[float]] = defaultdict(list)
    question_reports = []
    ordered_ids = [*questions, *(question_id for question_id in grouped if question_id not in questions)]
    for question_id in ordered_ids:
        attempts = grouped.get(question_id, [])
        question = questions.get(question_id, {"question": "Question details unavailable", "topic": "General", "category": "General"})
        scored = [a for a in attempts if not a.get("skipped") and a.get("evaluation")]
        last = scored[-1] if scored else None
        score = last["evaluation"].get("score") if last else None
        if isinstance(score, (int, float)):
            topic_values[str(question.get("topic") or question.get("category") or "General")].append(float(score))
        question_reports.append({
            "question_id": question_id, "question": question.get("question"), "category": question.get("category"), "topic": question.get("topic"),
            "score": score, "skipped": bool(attempts and attempts[-1].get("skipped")), "unanswered": not bool(attempts), "strengths": last["evaluation"].get("strengths", []) if last else [],
            "improvements": last["evaluation"].get("improvements", []) if last else ["Return to this question in a future practice session."],
            "attempts": [{"attempt": a.get("attempt", index + 1), "score": a.get("evaluation", {}).get("score")} for index, a in enumerate(attempts) if not a.get("skipped")],
            "improvement": round(scored[-1]["evaluation"].get("score", 0) - scored[0]["evaluation"].get("score", 0), 1) if len(scored) > 1 else None,
        })
    strengths = [name.replace("_", " ").title() for name, value in metrics.items() if value is not None and value >= 72]
    weak = [name.replace("_", " ").title() for name, value in sorted(metrics.items(), key=lambda item: item[1] if item[1] is not None else 101) if value is not None and value < 68]
    if not strengths and latest:
        best = max((name for name in METRICS if metrics[name] is not None), key=lambda name: metrics[name])
        strengths = [best.replace("_", " ").title()]
    if not weak and latest:
        weakest = min((name for name in METRICS if metrics[name] is not None), key=lambda name: metrics[name])
        weak = [weakest.replace("_", " ").title()]
    focus = weak or ["Answer Structure", "Technical Explanation", "Practice Consistency"]
    titles = [focus[0], focus[min(1, len(focus)-1)], "Core concepts", "One project story", "Follow-up depth", "Retry weak answers", "Complete mock interview"]
    plan = [
        {"day": i + 1, "title": title, "tasks": ([f"Practice two answers focused on {title.lower()}.", "Review one piece of feedback and retry once."] if i < 6 else ["Complete one mixed mock interview.", "Compare the report with this session and choose the next focus."])}
        for i, title in enumerate(titles)
    ]
    sources = {a["evaluation"].get("source", "offline") for a in latest}
    source = sources.pop() if len(sources) == 1 else ("mixed" if sources else "offline")
    started = session.get("started_at")
    finished = session.get("finished_at")
    duration_seconds = None
    try:
        if started and finished:
            duration_seconds = max(0, round((datetime.fromisoformat(finished) - datetime.fromisoformat(started)).total_seconds()))
    except (ValueError, TypeError):
        pass
    return {
        "overall_score": overall, "metrics": metrics, "strengths": strengths, "weak_areas": weak,
        "question_reports": question_reports, "topic_scores": {topic: _average(values) for topic, values in topic_values.items()},
        "improvement_plan": plan, "next_recommendation": f"Practice {focus[0].lower()} next, then retry one answer from this report.",
        "source": source, "source_note": "Scores are coaching signals from answer content, not a hiring prediction or verified measure of ability.",
        "answered_questions": len(latest), "skipped_questions": sum(1 for attempts in grouped.values() if attempts and attempts[-1].get("skipped")),
        "unanswered_questions": sum(1 for question_id in questions if question_id not in grouped),
        "duration_seconds": duration_seconds,
    }
