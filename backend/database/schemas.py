import re
from typing import Literal
from pydantic import BaseModel, Field, field_validator


class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address.")
        return value


class RegisterInput(LoginInput):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value):
        if not value.strip():
            raise ValueError("Enter your name.")
        return value.strip()


class InterviewConfig(BaseModel):
    interview_type: Literal["HR", "Technical", "Coding", "Resume", "Full Mock"] = "Full Mock"
    role: str = Field(default="Software Engineer Intern", min_length=1, max_length=120)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Intermediate"
    topics: list[str] = Field(default_factory=list, max_length=20)
    question_count: int = Field(default=5, ge=1, le=20)
    duration_minutes: int = Field(default=15, ge=1, le=120)
    company_style: str = Field(default="General Campus Placement", max_length=100)
    voice_enabled: bool = True
    feedback_mode: Literal["practice", "interview"] = "practice"
    resume_id: str | None = None
    save_transcript: bool = False
    question_id: str | None = None
    timed_practice: bool = False


class AnswerInput(BaseModel):
    answer: str = Field(min_length=1, max_length=20000)
    duration_seconds: float | None = Field(default=None, gt=0, le=7200)
    input_mode: Literal["text", "voice"] = "text"

    @field_validator("answer")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Please type or speak an answer first.")
        return value.strip()


class HintInput(BaseModel):
    level: int = Field(default=1, ge=1, le=3)


class NotesInput(BaseModel):
    notes: str = Field(max_length=10000)


class SettingsInput(BaseModel):
    theme: Literal["light", "dark", "system"] = "light"
    voice_enabled: bool = True
    volume: float = Field(default=0.8, ge=0, le=1)
    save_transcript: bool = False
    timed_practice: bool = False
    microphone_id: str = Field(default="", max_length=500)


class SaveQuestionInput(BaseModel):
    question: dict
    collection: str = Field(default="My practice", min_length=1, max_length=100)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value):
        if not isinstance(value.get("question"), str) or not value["question"].strip() or len(value["question"]) > 5000:
            raise ValueError("A question must contain valid question text.")
        import json
        if len(json.dumps(value)) > 20000:
            raise ValueError("This question is too large to save.")
        return value

