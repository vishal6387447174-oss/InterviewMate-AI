import asyncio
import copy
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from backend.api.auth import current_user
from backend.api.resume import get_resume
from backend.database.database import get_db
from backend.database.models import Answer, AnswerFeedback, InterviewRuntimeState, InterviewSession, PracticeSession, Progress, Question, SavedQuestion, Score, User, as_utc, uid, utcnow
from backend.database.schemas import AnswerInput, HintInput, InterviewConfig, NotesInput
from backend.interview.interview_engine import create_questions, evaluate_answer, generate_report, get_hint, make_followup, understand_question
from backend.interview.question_bank import get_question_bank

router = APIRouter(prefix="/api/interview", tags=["Interviews"])
LOCKS: dict[str, asyncio.Lock] = {}
METRIC_NAMES = ["technical_accuracy", "relevance", "clarity", "structure", "completeness", "communication"]
RUNTIME_TTL_HOURS = 24


def iso(value):
    utc_value = as_utc(value)
    return utc_value.isoformat() if utc_value else None


def find_session(session_id, user_id, db):
    row = db.scalar(select(InterviewSession).where(InterviewSession.id == session_id, InterviewSession.user_id == user_id))
    if not row:
        raise HTTPException(404, "Interview not found.")
    return row


def prune_runtime_states(db: Session) -> None:
    db.execute(delete(InterviewRuntimeState).where(InterviewRuntimeState.expires_at <= utcnow()))


def state_from_row(row, db):
    prune_runtime_states(db)
    runtime = db.get(InterviewRuntimeState, row.id)
    if runtime:
        expires_at = as_utc(runtime.expires_at)
        if expires_at and expires_at > utcnow():
            return copy.deepcopy(runtime.state)
        db.delete(runtime)
        db.flush()
    questions = [item.data for item in db.scalars(select(Question).where(Question.session_id == row.id).order_by(Question.position))]
    answers = []
    for answer in db.scalars(select(Answer).where(Answer.session_id == row.id).order_by(Answer.created_at, Answer.attempt)):
        feedback = db.get(AnswerFeedback, answer.id)
        answers.append({"id": answer.id, "question_id": answer.question_id, "text": answer.text or "", "duration_seconds": answer.duration_seconds, "input_mode": answer.input_mode, "attempt": answer.attempt, "evaluation": feedback.data if feedback else {}, "skipped": answer.skipped})
    return {"id": row.id, "config": row.config, "status": row.status, "questions": questions, "current_index": row.current_index, "answers": answers, "started_at": iso(row.started_at), "finished_at": iso(row.finished_at), "report": row.report, "notes": row.notes}


def sanitized_question(question, config):
    safe = copy.deepcopy(question)
    if (not config.get("save_transcript") and (question.get("is_followup") or question.get("parent_question_id") or str(question.get("id", "")).startswith("followup"))) or config.get("_private_resume"):
        safe["question"] = f"Practice question about {question.get('topic') or question.get('category', 'your experience')}. Personal details were not saved."
        safe["testing"] = ["Explain the relevant concept", "Use your own example"]
        safe["framework"] = ["Context", "Approach", "Result"]
        safe["hints"] = []
        safe["expected_concepts"] = []
        safe.pop("context", None)
    return safe


def sanitized_evaluation(evaluation):
    safe = {key: evaluation.get(key) for key in ["score", *METRIC_NAMES, "source", "source_note", "attempt_comparison"] if key in evaluation}
    safe["strengths"] = [f"{name.replace('_', ' ').capitalize()} showed a solid foundation." for name in METRIC_NAMES if (evaluation.get(name) or 0) >= 70]
    safe["improvements"] = [f"Practice {name.replace('_', ' ')} with a clear example." for name in METRIC_NAMES if evaluation.get(name) is not None and evaluation[name] < 70]
    safe["follow_up_question"] = None
    metrics = evaluation.get("communication_metrics", {})
    safe["communication_metrics"] = {key: value for key, value in metrics.items() if isinstance(value, (int, float, bool)) or value is None}
    return safe


def safe_state(state):
    safe = copy.deepcopy(state)
    safe["questions"] = [sanitized_question(q, state["config"]) for q in state["questions"]]
    if not state["config"].get("save_transcript") or state["config"].get("_private_resume"):
        for answer in safe["answers"]:
            answer["text"] = ""
            answer["evaluation"] = sanitized_evaluation(answer["evaluation"])
    return safe


def persist_state(row, state, db, new_answer=None, keep_runtime=True):
    row.status = state["status"]
    row.current_index = state["current_index"]
    db.execute(delete(Question).where(Question.session_id == row.id))
    for index, question in enumerate(state["questions"]):
        db.add(Question(session_id=row.id, position=index, data=sanitized_question(question, state["config"])))
    if new_answer:
        save = state["config"].get("save_transcript") and not state["config"].get("_private_resume")
        db.add(Answer(id=new_answer["id"], session_id=row.id, question_id=new_answer["question_id"], text=new_answer["text"] if save else None, duration_seconds=new_answer["duration_seconds"], input_mode=new_answer["input_mode"], attempt=new_answer["attempt"], skipped=new_answer["skipped"]))
        db.flush()
        db.add(AnswerFeedback(answer_id=new_answer["id"], data=new_answer["evaluation"] if save else sanitized_evaluation(new_answer["evaluation"])))
    if keep_runtime:
        now = utcnow()
        expires_at = now + timedelta(hours=RUNTIME_TTL_HOURS)
        runtime = db.get(InterviewRuntimeState, row.id)
        if runtime:
            runtime.state = copy.deepcopy(state)
            runtime.expires_at = expires_at
            runtime.updated_at = now
        else:
            db.add(InterviewRuntimeState(session_id=row.id, state=copy.deepcopy(state), expires_at=expires_at, updated_at=now))
    else:
        db.execute(delete(InterviewRuntimeState).where(InterviewRuntimeState.session_id == row.id))
    db.commit()


def public_state(state, latest=None):
    result = copy.deepcopy(state)
    result["config"] = {key: value for key, value in result["config"].items() if not key.startswith("_")}
    index = result["current_index"]
    result["current_question"] = result["questions"][index] if index < len(result["questions"]) and result["status"] == "active" else None
    if result["config"]["feedback_mode"] == "interview" and result["status"] == "active":
        for answer in result["answers"]:
            answer.pop("evaluation", None)
        result["latest_evaluation"] = None
    else:
        result["latest_evaluation"] = latest
    return result


def current_question(state):
    if state["status"] != "active":
        raise HTTPException(409, "This interview is complete.")
    if state["current_index"] >= len(state["questions"]):
        raise HTTPException(409, "All questions are answered. Finish the interview to see your report.")
    return state["questions"][state["current_index"]]


@router.post("/create", status_code=201)
def create(payload: InterviewConfig, user: User = Depends(current_user), db: Session = Depends(get_db)):
    config = payload.model_dump()
    resume = get_resume(payload.resume_id, user.id, db) if payload.resume_id else None
    if payload.interview_type == "Resume" and not resume:
        raise HTTPException(422, "Upload or select a resume to start a resume interview.")
    config["_private_resume"] = bool(resume and not resume.get("saved"))
    questions = create_questions(config, resume)
    if payload.question_id:
        saved = db.scalar(select(SavedQuestion).where(SavedQuestion.user_id == user.id, SavedQuestion.id == payload.question_id))
        if not saved:
            saved = next((row for row in db.scalars(select(SavedQuestion).where(SavedQuestion.user_id == user.id)) if row.question.get("id") == payload.question_id), None)
        if saved:
            chosen = {**saved.question, "id": saved.question.get("id", saved.id)}
            questions = [chosen] + [q for q in questions if q["id"] != chosen["id"]]
            questions = questions[:payload.question_count]
        else:
            chosen = next((question for question in get_question_bank() if question["id"] == payload.question_id), None)
            if chosen:
                questions = [chosen] + [q for q in questions if q["id"] != chosen["id"]]
                questions = questions[:payload.question_count]
    if not questions:
        raise HTTPException(422, "No questions are available for this configuration.")
    row = InterviewSession(id=uid(), user_id=user.id, config=config, started_at=utcnow())
    db.add(row)
    db.flush()
    if payload.feedback_mode == "practice":
        db.add(PracticeSession(session_id=row.id, user_id=user.id))
    state = {"id": row.id, "config": config, "status": "active", "questions": questions, "current_index": 0, "answers": [], "started_at": iso(row.started_at), "finished_at": None, "report": None, "notes": ""}
    persist_state(row, state, db)
    return public_state(state)


@router.get("/{session_id}")
def get_interview(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = find_session(session_id, user.id, db)
    return public_state(state_from_row(row, db))


async def submit(session_id, payload, retry, user, db):
    async with LOCKS.setdefault(session_id, asyncio.Lock()):
        row = find_session(session_id, user.id, db)
        state = state_from_row(row, db)
        if state["status"] != "active":
            raise HTTPException(409, "This interview is complete.")
        if retry:
            if not state["answers"] or state["answers"][-1]["skipped"]:
                raise HTTPException(409, "Answer a question before retrying.")
            question_id = state["answers"][-1]["question_id"]
            question = next(q for q in state["questions"] if q["id"] == question_id)
        else:
            question = current_question(state)
        previous = [a for a in state["answers"] if a["question_id"] == question["id"]]
        duration = payload.duration_seconds if payload.input_mode == "voice" else None
        evaluation = await evaluate_answer(question, payload.answer, duration, state["answers"])
        if previous:
            prior = previous[-1]["evaluation"]
            evaluation["attempt_comparison"] = {"previous_score": prior.get("score", 0), "current_score": evaluation["score"], "improvement": round(evaluation["score"] - prior.get("score", 0), 1), "improved_metrics": [name for name in METRIC_NAMES if (evaluation.get(name) or 0) > (prior.get(name) or 0)]}
        answer = {"id": uid(), "question_id": question["id"], "text": payload.answer, "duration_seconds": duration, "input_mode": payload.input_mode, "attempt": len(previous) + 1, "evaluation": evaluation, "skipped": False}
        state["answers"].append(answer)
        if not retry:
            state["current_index"] += 1
            if state["current_index"] < len(state["questions"]):
                followup = make_followup(question, payload.answer, evaluation, [q["question"] for q in state["questions"]])
                if followup:
                    followup["is_followup"] = True
                    followup["parent_question_id"] = question["id"]
                    # Replace one remaining slot to honor the configured length.
                    state["questions"].insert(state["current_index"], followup)
                    state["questions"] = state["questions"][:state["config"]["question_count"]]
        persist_state(row, state, db, answer)
        return public_state(state, evaluation)


@router.post("/{session_id}/answer")
async def answer(session_id: str, payload: AnswerInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return await submit(session_id, payload, False, user, db)


@router.post("/{session_id}/retry")
async def retry(session_id: str, payload: AnswerInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return await submit(session_id, payload, True, user, db)


@router.post("/{session_id}/skip")
async def skip(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    async with LOCKS.setdefault(session_id, asyncio.Lock()):
        row = find_session(session_id, user.id, db)
        state = state_from_row(row, db)
        question = current_question(state)
        answer = {"id": uid(), "question_id": question["id"], "text": "", "duration_seconds": None, "input_mode": "text", "attempt": 1, "evaluation": {}, "skipped": True}
        state["answers"].append(answer)
        state["current_index"] += 1
        persist_state(row, state, db, answer)
        return public_state(state)


@router.post("/{session_id}/hint")
def hint(session_id: str, payload: HintInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return get_hint(current_question(state_from_row(find_session(session_id, user.id, db), db)), payload.level)


@router.get("/{session_id}/understand")
def understand(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return understand_question(current_question(state_from_row(find_session(session_id, user.id, db), db)))


def complete_report(row, state):
    return {**generate_report(state), "id": row.id, "config": {k: v for k, v in state["config"].items() if not k.startswith("_")}, "role": state["config"]["role"], "interview_type": state["config"]["interview_type"], "started_at": state["started_at"], "finished_at": state["finished_at"], "notes": state.get("notes", "")}


@router.post("/{session_id}/finish")
async def finish(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    async with LOCKS.setdefault(session_id, asyncio.Lock()):
        row = find_session(session_id, user.id, db)
        state = state_from_row(row, db)
        if state["status"] == "completed":
            return state["report"] or row.report
        state["status"] = "completed"
        row.finished_at = utcnow()
        state["finished_at"] = iso(row.finished_at)
        report = complete_report(row, state)
        row.report = complete_report(row, safe_state(state))
        state["report"] = report
        if report.get("overall_score") is not None and not db.get(Score, row.id):
            db.add(Score(session_id=row.id, overall=report["overall_score"], metrics=report.get("metrics", {})))
        for topic, value in report.get("topic_scores", {}).items():
            if isinstance(value, (int, float)):
                db.add(Progress(user_id=user.id, session_id=row.id, topic=topic, score=value))
        # No raw transcript survives interview completion without explicit consent.
        if not state["config"].get("save_transcript") or state["config"].get("_private_resume"):
            for item in state["answers"]:
                item["text"] = ""
        persist_state(row, state, db, keep_runtime=False)
        return report


@router.get("/{session_id}/report")
def report(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = find_session(session_id, user.id, db)
    if row.status != "completed":
        raise HTTPException(409, "Finish your interview to generate a report.")
    return state_from_row(row, db)["report"] or row.report


@router.post("/{session_id}/notes")
def notes(session_id: str, payload: NotesInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = find_session(session_id, user.id, db)
    row.notes = payload.notes
    if row.report:
        row.report = {**row.report, "notes": payload.notes}
    runtime = db.get(InterviewRuntimeState, session_id)
    if runtime:
        updated_state = copy.deepcopy(runtime.state)
        updated_state["notes"] = payload.notes
        if updated_state.get("report"):
            updated_state["report"]["notes"] = payload.notes
        runtime.state = updated_state
        runtime.updated_at = utcnow()
    db.commit()
    return {"notes": payload.notes}
