"""Construct specific, nonjudgmental feedback from observed rubric signals."""


def generate_feedback(question: dict, present: list[str], missing: list[str], signals: dict) -> tuple[list[str], list[str]]:
    strengths: list[str] = []
    improvements: list[str] = []
    if present:
        strengths.append("You addressed these relevant concepts: " + ", ".join(present[:3]) + ".")
    if signals["has_example"]:
        strengths.append("You included an example to make your explanation concrete.")
    if signals["has_contribution"]:
        strengths.append("You identified an action you personally took.")
    if signals["has_result"]:
        strengths.append("You described an outcome or learning.")
    if signals["explanatory"]:
        strengths.append("You connected ideas with explanation or sequencing.")
    if not strengths:
        strengths.append("You made an attempt; use the framework to build your next version.")
    if missing:
        improvements.append("Make your reasoning about " + ", ".join(missing[:3]) + " explicit; the offline matcher did not detect these concepts.")
    if not signals["has_example"]:
        improvements.append("Add one small example and explain why it supports your answer.")
    if question.get("category", "").lower() in {"hr", "projects", "resume"}:
        if not signals["has_contribution"]:
            improvements.append("Separate what you personally did from what the team did.")
        if not signals["has_result"]:
            improvements.append("Close with the outcome or lesson. Use a measurement only if you actually have one.")
    if not signals["explanatory"]:
        improvements.append("Use the suggested structure to connect your main point, reasoning, and conclusion.")
    if not signals["substantive"]:
        improvements.insert(0, "Start with what you do know, then develop two or three relevant points.")
    if not improvements:
        improvements.append("Deepen your answer with a limitation, alternative, or specific verification step.")
    return strengths[:4], improvements[:4]
