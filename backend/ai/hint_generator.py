"""Three-step hints reveal an explanation only after explicit progression."""


def understand_question(question: dict) -> dict:
    return {
        "testing": question.get("testing") or ["Understanding the main concept", "Explaining your reasoning", "Applying a concrete example"],
        "framework": question.get("framework") or ["Main point", "Reasoning", "Example", "Takeaway"],
        "encouragement": "Build an answer in your own words. A real example is more useful than a memorized script.",
    }


def get_hint(question: dict, level: int) -> dict:
    level = max(1, min(3, level))
    concepts = question.get("expected_concepts", [])
    hints = question.get("hints") or [
        "Start by identifying the main idea in the question and one example you know.",
        "Consider these concepts: " + ", ".join(concepts[:3]) + ". Explain how they connect.",
        "Work through this structure: " + " → ".join(understand_question(question)["framework"]) + ". Relate each step to your own reasoning or experience.",
    ]
    return {"level": level, "hint": hints[min(level - 1, len(hints) - 1)], "label": ("Direction", "Key concept", "Explanation")[level - 1], "has_more": level < 3}

