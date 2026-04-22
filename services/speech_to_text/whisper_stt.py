import time
import os
import tempfile
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '..', '.env'))

async def transcribe_audio(audio_bytes: bytes, language_hint: str = None) -> dict:
    """
    Transcribe audio bytes using Groq's Whisper API (free + fast).
    Returns transcribed text, detected language, and latency.
    """
    from groq import AsyncGroq

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return {
            "text": "",
            "language": "unknown",
            "latency_ms": 0,
            "success": False,
            "error": "GROQ_API_KEY not set"
        }

    client = AsyncGroq(api_key=api_key)
    start_time = time.time()

    # Write audio bytes to temp file
    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        with open(tmp_path, "rb") as audio_file:
            params = {
                "model": "whisper-large-v3-turbo",  # Groq's fastest Whisper model
                "file": audio_file,
                "response_format": "verbose_json",
            }
            if language_hint:
                params["language"] = language_hint

            response = await client.audio.transcriptions.create(**params)

        latency_ms = round((time.time() - start_time) * 1000, 2)
        print(f"[STT LATENCY] {latency_ms}ms")

        return {
            "text": response.text,
            "language": getattr(response, "language", "en"),
            "latency_ms": latency_ms,
            "success": True
        }

    except Exception as e:
        latency_ms = round((time.time() - start_time) * 1000, 2)
        print(f"[STT ERROR] {type(e).__name__}: {e}")
        return {
            "text": "",
            "language": "unknown",
            "latency_ms": latency_ms,
            "success": False,
            "error": str(e)
        }

    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass