from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api import auth, interview, meta, progress, questions, resume, settings, speech
from backend.config import CORS_ORIGINS
from backend.database.database import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="InterviewMate AI API",
    description="Interview preparation and coaching API. Scores are coaching metrics, not hiring predictions.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for api_router in (meta.router, auth.router, settings.router, resume.router, interview.router, progress.router, questions.router, speech.router):
    app.include_router(api_router)


@app.exception_handler(Exception)
async def unexpected_error(_: Request, __: Exception):
    return JSONResponse(status_code=500, content={"detail": "Something unexpected happened. Your interview data was not changed; please try again."})

