"""Observable text signals. This is an approximate rubric, not fact checking."""
import re
from collections import Counter

METRICS = ("technical_accuracy", "relevance", "clarity", "structure", "completeness", "communication")
STOP_WORDS = set("a an and are as at be by can do for from how i in is it of on or that the this to what when which with would you your explain describe tell about does was were have has will".split())
ALIASES = {
    "complexity": ["big o", "o(n)", "o(1)", "o(log", "linear", "quadratic"],
    "time complexity": ["o(n)", "o(log", "linear time", "constant time"],
    "space complexity": ["o(1)", "extra memory", "constant space", "auxiliary space"],
    "example": ["for example", "for instance", "such as", "e.g.", "in my project"],
    "result": ["result", "outcome", "improved", "reduced", "increased", "delivered", "learned"],
    "contribution": ["i built", "i implemented", "i designed", "i developed", "i wrote", "i tested", "my role"],
    "learning": ["learned", "learnt", "next time", "lesson", "improve"],
    "mutable": ["modify", "change in place", "can change", "mutability"],
    "immutable": ["cannot change", "can't change", "unchangeable", "immutability"],
    "encapsulation": ["private", "hide implementation", "hiding", "access control"],
    "edge cases": ["empty", "null", "duplicate", "negative", "boundary", "edge case"],
    "validation": ["validate", "invalid", "sanitize", "check input"],
    "trade-offs": ["tradeoff", "trade-off", "however", "drawback", "cost", "versus"],
    "testing": ["test", "assert", "verify", "benchmark"],
}


def tokens(text: str) -> list[str]:
    return re.findall(r"[\w]+(?:['-][\w]+)*", text.lower(), flags=re.UNICODE)


def concept_present(concept: str, text: str) -> bool:
    """Whole-word/phrase matching avoids e.g. 'class' matching 'classic'."""
    lower = text.lower()
    phrases = [concept.lower(), *ALIASES.get(concept.lower(), [])]
    return any(re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", lower) for phrase in phrases)


def communication_metrics(answer: str, duration_seconds: float | None = None) -> dict:
    words = tokens(answer)
    counts = Counter(words)
    # 'like' is ambiguous in written English, so it is not automatically a filler.
    fillers = {word: counts[word] for word in ("um", "uh", "erm", "basically", "actually") if counts[word]}
    you_know = len(re.findall(r"\byou know\b", answer.lower()))
    if you_know:
        fillers["you know"] = you_know
    triples = Counter(" ".join(words[i:i + 3]) for i in range(max(0, len(words) - 2)))
    repeated = [phrase for phrase, count in triples.items() if count >= 3][:5]
    duration = duration_seconds if duration_seconds and duration_seconds > 0 else None
    pace = round(len(words) * 60 / duration) if duration else None
    return {
        "word_count": len(words), "duration_seconds": duration,
        "words_per_minute": pace, "filler_words": fillers,
        "filler_count": sum(fillers.values()), "repeated_phrases": repeated,
        "long_pauses": None,
        "pace_guidance": (
            "Optional estimate from transcript and elapsed time. Choose a pace that feels comfortable."
            if pace is not None else "Pace is available when an answer duration is provided."
        ),
        "pause_guidance": "Pause detection is unavailable without audio timing data.",
        "confidence_indicators": {
            "supported_claims": bool(re.search(r"\b(because|for example|measured|tested|observed)\b", answer, re.I)),
            "personal_contribution": concept_present("contribution", answer),
            "note": "Content signals only; these do not infer confidence, personality, or ability.",
        },
    }


def score_text(question: dict, answer: str) -> tuple[dict, list[str], list[str], dict]:
    words = tokens(answer)
    content_words = [word for word in words if word not in STOP_WORDS]
    concepts = question.get("expected_concepts", [])
    present = [concept for concept in concepts if concept_present(concept, answer)]
    missing = [concept for concept in concepts if concept not in present]
    coverage = len(present) / max(len(concepts), 1)
    technical = question.get("category", "").lower() in {"technical", "coding"}
    prompt_words = set(tokens(question.get("question", ""))) - STOP_WORDS
    overlap = len(set(content_words) & prompt_words) / max(min(len(prompt_words), 5), 1)
    explanatory = len(re.findall(r"\b(because|therefore|while|whereas|means|so that|for example|for instance|then|first|finally|however)\b", answer, re.I))
    has_example = concept_present("example", answer)
    has_contribution = concept_present("contribution", answer)
    has_result = concept_present("result", answer)
    evidence = bool(re.search(r"\b\d+(?:\.\d+)?\s*(?:%|ms|seconds?|users?|tests?)\b", answer, re.I))
    unique_ratio = len(set(content_words)) / max(len(content_words), 1)
    substantive = len(content_words) >= 5
    # Breadth and explanation, not length alone, drive coverage/accuracy estimates.
    relevance = min(92, 20 + 45 * coverage + 30 * min(overlap, 1) + 5 * has_example)
    accuracy = 18 + 60 * coverage + min(explanatory * 3, 12) if technical else 25 + 32 * coverage + 12 * has_example + 12 * has_contribution + 8 * has_result
    structure = min(92, 25 + min(explanatory, 4) * 10 + 10 * has_example + 10 * has_result)
    completeness = min(92, 18 + 58 * coverage + 8 * has_example + 8 * evidence)
    clarity = min(90, 40 + min(explanatory * 5, 20) + min(unique_ratio, .75) * 30)
    communication = min(90, .55 * clarity + .45 * structure)
    if not substantive:
        relevance, accuracy, structure, completeness, clarity, communication = 12, 10, 12, 8, 20, 16
    if re.fullmatch(r"\s*(i\s+)?(?:don'?t know|do not know|not sure|no idea)[.!?\s]*", answer, re.I):
        relevance, accuracy, structure, completeness, clarity, communication = 10, 5, 10, 5, 20, 15
    if unique_ratio < .22 and len(words) > 30:
        # A keyword repeated many times is not evidence of a complete explanation.
        completeness *= .5
        clarity *= .7
        accuracy = min(accuracy, 45)
    if technical and coverage == 0:
        accuracy = min(accuracy, 28)
        completeness = min(completeness, 28)
    metrics = dict(zip(METRICS, (accuracy, relevance, clarity, structure, completeness, communication)))
    metrics = {name: round(max(0, min(value, 100)), 1) for name, value in metrics.items()}
    weights = (.28, .20, .15, .12, .15, .10) if technical else (.10, .25, .15, .20, .15, .15)
    metrics["score"] = round(sum(metrics[name] * weight for name, weight in zip(METRICS, weights)), 1)
    signals = {"has_example": has_example, "has_contribution": has_contribution, "has_result": has_result, "explanatory": explanatory, "substantive": substantive, "evidence": evidence}
    return metrics, present, missing, signals
