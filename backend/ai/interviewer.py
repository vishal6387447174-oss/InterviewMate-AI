"""Public facade for provider status used by API and interview orchestration."""
from backend.ai.provider import provider_configured, provider_name


def status() -> dict:
    configured = provider_configured()
    return {
        "provider": provider_name(),
        "configured": configured,
        "mode": "ai" if configured else "offline",
        "message": "AI coaching is configured." if configured else "Practice mode is available with the local coaching rubric.",
    }

