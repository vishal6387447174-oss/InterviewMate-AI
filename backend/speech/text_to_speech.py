"""Text-to-speech boundary for future server providers."""


def capability() -> dict:
    return {"implementation": "browser-speech-synthesis", "server_available": False, "stores_audio": False}
