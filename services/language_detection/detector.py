import os
from langdetect import detect, DetectorFactory
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '..', '.env'))

# Makes langdetect deterministic (same input = same output every time)
DetectorFactory.seed = 0

# Languages we support
SUPPORTED_LANGUAGES = {"en", "hi", "ta"}

# langdetect code → our standard code
LANGUAGE_MAP = {
    "en": "en",
    "hi": "hi",
    "ta": "ta",
    "te": "ta",   # Telugu sometimes confused with Tamil — fallback to Tamil
    "mr": "hi",   # Marathi sometimes confused with Hindi — fallback to Hindi
}

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil"
}

def detect_language(text: str) -> dict:
    """
    Detect language from text.
    Returns language code, name, and confidence flag.
    """
    if not text or len(text.strip()) < 3:
        return {
            "code": "en",
            "name": "English",
            "confident": False,
            "raw": "unknown"
        }

    try:
        raw_code = detect(text)
        normalized = LANGUAGE_MAP.get(raw_code, "en")  # default to English if unknown

        return {
            "code": normalized,
            "name": LANGUAGE_NAMES.get(normalized, "English"),
            "confident": normalized in SUPPORTED_LANGUAGES,
            "raw": raw_code
        }

    except Exception:
        return {
            "code": "en",
            "name": "English",
            "confident": False,
            "raw": "error"
        }
    
    # Warm up on import so first real call is fast
try:
    detect_language("warm up")
except Exception:
    pass