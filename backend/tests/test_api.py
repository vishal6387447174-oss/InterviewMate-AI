import os
from pathlib import Path

TEST_DATABASE = Path(__file__).with_name("interviewmate_test.db")
if TEST_DATABASE.exists():
    TEST_DATABASE.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DATABASE.as_posix()}"
os.environ["AI_PROVIDER"] = "offline"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from backend.database.database import SessionLocal  # noqa: E402
from backend.database.models import Answer, InterviewRuntimeState, User  # noqa: E402
from backend.main import app  # noqa: E402


def register(client: TestClient, email="learner@example.com"):
    response = client.post("/api/auth/register", json={"name": "Vishal Learner", "email": email, "password": "correct horse battery"})
    assert response.status_code == 201, response.text
    return response.json()["user"]


def test_complete_interview_flow_and_privacy():
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["database"]["status"] == "ok"
        user = register(client)
        assert client.get("/api/auth/me").json()["user"]["id"] == user["id"]
        with SessionLocal() as db:
            stored = db.scalar(select(User).where(User.email == "learner@example.com"))
            assert stored and stored.password_hash != "correct horse battery"
            assert stored.password_hash.startswith("scrypt$")

        config = client.get("/api/config")
        assert config.status_code == 200
        assert "Python" in config.json()["topics"]
        created = client.post("/api/interview/create", json={
            "interview_type": "Technical", "role": "Python Developer", "difficulty": "Beginner", "topics": ["Python"],
            "question_count": 3, "duration_minutes": 5, "company_style": "Startup", "voice_enabled": False,
            "feedback_mode": "practice", "save_transcript": False,
        })
        assert created.status_code == 201, created.text
        state = created.json()
        session_id = state["id"]
        first_question = state["current_question"]
        assert len(state["questions"]) == 3

        understanding = client.get(f"/api/interview/{session_id}/understand")
        assert understanding.status_code == 200
        assert understanding.json()["testing"]
        assert client.post(f"/api/interview/{session_id}/hint", json={"level": 1}).json()["has_more"] is True
        assert client.post(f"/api/interview/{session_id}/hint", json={"level": 3}).json()["has_more"] is False

        answer = client.post(f"/api/interview/{session_id}/answer", json={"answer": "For example, I used Python in a project, tested the result, and learned from an edge case.", "duration_seconds": 30, "input_mode": "voice"})
        assert answer.status_code == 200, answer.text
        assert answer.json()["latest_evaluation"]["source"] == "offline"
        assert answer.json()["latest_evaluation"]["communication_metrics"]["words_per_minute"]

        retry = client.post(f"/api/interview/{session_id}/retry", json={"answer": "I used Python in a project because its libraries fit the problem. I implemented validation, wrote tests for edge cases, verified the result, and documented what I learned.", "input_mode": "text"})
        assert retry.status_code == 200, retry.text
        assert retry.json()["latest_evaluation"]["attempt_comparison"]["previous_score"] >= 0

        assert client.post("/api/questions/save", json={"question": first_question, "collection": "Python review"}).status_code == 201
        assert len(client.get("/api/questions/saved").json()) == 1
        assert client.post(f"/api/interview/{session_id}/skip").status_code == 200
        # Answer whichever adaptive or final question remains.
        current = client.get(f"/api/interview/{session_id}").json()
        if current["current_question"]:
            assert client.post(f"/api/interview/{session_id}/answer", json={"answer": "I would first clarify the requirement, explain the trade-off, test an example, and verify the outcome.", "input_mode": "text"}).status_code == 200

        with SessionLocal() as db:
            assert db.get(InterviewRuntimeState, session_id) is not None

        finished = client.post(f"/api/interview/{session_id}/finish")
        assert finished.status_code == 200, finished.text
        report = finished.json()
        assert report["overall_score"] is not None
        assert report["improvement_plan"] and len(report["improvement_plan"]) == 7
        assert "hiring prediction" in report["source_note"]
        assert client.get(f"/api/interview/{session_id}/report").status_code == 200
        assert client.post(f"/api/interview/{session_id}/notes", json={"notes": "Review Python examples."}).json()["notes"]
        dashboard = client.get("/api/dashboard").json()
        assert dashboard["sessions_count"] == 1
        assert dashboard["average_score"] is not None
        assert client.get("/api/progress").json()["improvement_plan"]
        assert len(client.get("/api/history").json()) == 1
        with SessionLocal() as db:
            answers = list(db.scalars(select(Answer).where(Answer.session_id == session_id)))
            assert answers
            assert all(item.text is None for item in answers)
            assert db.get(InterviewRuntimeState, session_id) is None


def test_auth_isolation_settings_and_invalid_resume():
    with TestClient(app) as owner, TestClient(app) as stranger:
        register(owner, "owner@example.com")
        created = owner.post("/api/interview/create", json={"interview_type": "HR", "role": "Software Engineer Intern", "difficulty": "Intermediate", "topics": [], "question_count": 1, "duration_minutes": 5, "company_style": "Startup", "voice_enabled": False, "feedback_mode": "interview", "save_transcript": True})
        session_id = created.json()["id"]
        register(stranger, "stranger@example.com")
        assert stranger.get(f"/api/interview/{session_id}").status_code == 404
        updated = owner.put("/api/settings", json={"theme": "dark", "voice_enabled": False, "volume": .4, "save_transcript": True, "timed_practice": True, "microphone_id": ""})
        assert updated.status_code == 200
        assert owner.get("/api/settings").json()["theme"] == "dark"
        invalid = owner.post("/api/resume/upload", files={"file": ("resume.pdf", b"not a pdf", "application/pdf")}, data={"save": "false"})
        assert invalid.status_code == 422
        assert "valid PDF" in invalid.json()["detail"]
        assert owner.post("/api/auth/logout").status_code == 200
        assert owner.get("/api/dashboard").status_code == 401

