"""Speech-to-text boundary for future server providers.

The MVP deliberately uses explicit browser SpeechRecognition activation and does
not upload or persist audio. This function exists so a consent-based provider can
be added without coupling it to interview logic.
"""


def capability() -> dict:
    return {"implementation": "browser-web-speech", "server_available": False, "stores_audio": False}

