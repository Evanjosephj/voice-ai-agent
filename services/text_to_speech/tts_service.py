import time
import io
import os
from gtts import gTTS

# Language code mapping for gTTS
LANGUAGE_MAP = {
    "en": "en",
    "hi": "hi",
    "ta": "ta"
}

async def text_to_speech(text: str, language_code: str = "en") -> dict:
    """
    Convert text to speech using gTTS (Google TTS - free).
    Returns audio bytes and latency.
    Supports English, Hindi, Tamil.
    """
    start_time = time.time()

    try:
        lang = LANGUAGE_MAP.get(language_code, "en")

        # Clean text for TTS - remove any markdown artifacts
        clean_text = text.replace("*", "").replace("#", "").replace("_", "").strip()

        if not clean_text:
            return {
                "audio_bytes": b"",
                "latency_ms": 0,
                "success": False,
                "error": "Empty text"
            }

        # Generate speech
        tts = gTTS(text=clean_text, lang=lang, slow=False)

        # Write to bytes buffer
        audio_buffer = io.BytesIO()
        tts.write_to_fp(audio_buffer)
        audio_buffer.seek(0)
        audio_bytes = audio_buffer.read()

        latency_ms = round((time.time() - start_time) * 1000, 2)
        print(f"[TTS] lang={lang} | chars={len(clean_text)} | latency={latency_ms}ms")

        return {
            "audio_bytes": audio_bytes,
            "latency_ms": latency_ms,
            "format": "mp3",
            "language": lang,
            "success": True
        }

    except Exception as e:
        latency_ms = round((time.time() - start_time) * 1000, 2)
        print(f"[TTS ERROR] {type(e).__name__}: {e}")
        return {
            "audio_bytes": b"",
            "latency_ms": latency_ms,
            "success": False,
            "error": str(e)
        }


async def test_tts():
    """Quick test for all 3 languages"""
    tests = [
        ("Your appointment is confirmed for tomorrow at 10:30 AM.", "en"),
        ("आपका अपॉइंटमेंट कल सुबह 10:30 बजे है।", "hi"),
        ("உங்கள் சந்திப்பு நாளை காலை 10:30 மணிக்கு உறுதிப்படுத்தப்பட்டது.", "ta"),
    ]
    for text, lang in tests:
        result = await text_to_speech(text, lang)
        status = "✅" if result["success"] else "❌"
        print(f"{status} [{lang}] {len(result['audio_bytes'])} bytes | {result['latency_ms']}ms")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_tts())