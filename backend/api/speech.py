from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/speech", tags=["Speech"])


@router.get("/capabilities")
def capabilities():
    return {
        "input": "browser-web-speech",
        "output": "browser-speech-synthesis",
        "stores_audio": False,
        "message": "Voice availability depends on your browser. Text input is always available.",
    }


@router.post("/transcribe", include_in_schema=False)
def transcribe_unavailable():
    raise HTTPException(501, "Server transcription is unavailable. Use supported browser voice input or type your answer.")


@router.post("/synthesize", include_in_schema=False)
def synthesize_unavailable():
    raise HTTPException(501, "Server speech synthesis is unavailable. Use browser voice responses or read the text on screen.")

