"""Load and validate the finite local question bank once per process."""
import json
from functools import lru_cache
from pathlib import Path

from backend.domain import InterviewQuestion

TOPICS = ["C", "C++", "Python", "Java", "OOP", "DBMS", "SQL", "Operating Systems", "Computer Networks", "DSA", "Web Development", "React", "JavaScript", "AI/ML"]
DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]
ROLES = ["Software Engineer Intern", "Frontend Developer", "Backend Developer", "Full Stack Developer", "Data Analyst", "Data Scientist", "Python Developer", "Java Developer", "AI/ML Intern", "Cloud Engineer", "Cybersecurity Intern", "General Campus Placement"]
STYLES = ["Startup", "Service-Based Company", "Product Company", "General Campus Placement"]
ROLE_TOPICS = {
    "Software Engineer Intern": ["OOP", "Python", "DSA", "SQL"],
    "Frontend Developer": ["React", "JavaScript", "Web Development"],
    "Backend Developer": ["DBMS", "SQL", "Computer Networks", "Python"],
    "Full Stack Developer": ["React", "Web Development", "DBMS", "JavaScript"],
    "Data Analyst": ["SQL", "Python", "DBMS"],
    "Data Scientist": ["AI/ML", "Python", "SQL"],
    "Python Developer": ["Python", "OOP", "DSA"],
    "Java Developer": ["Java", "OOP", "DSA"],
    "AI/ML Intern": ["AI/ML", "Python", "DSA"],
    "Cloud Engineer": ["Computer Networks", "Operating Systems", "Web Development"],
    "Cybersecurity Intern": ["Computer Networks", "Operating Systems", "Web Development"],
    "General Campus Placement": ["OOP", "DBMS", "Operating Systems", "DSA"],
}


@lru_cache(maxsize=1)
def load_question_bank() -> tuple[dict, ...]:
    path = Path(__file__).resolve().parents[1] / "data" / "questions.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    return tuple(InterviewQuestion.model_validate(row).model_dump() for row in rows)


def get_question_bank() -> list[dict]:
    return [dict(row) for row in load_question_bank()]
