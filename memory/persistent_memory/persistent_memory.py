import json
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '..', '.env'))

PATIENT_TTL = 86400 * 30    # 30 days

class PersistentMemory:
    """
    Long-term patient memory across sessions.
    Stores: preferred language, preferred doctor, past appointments.
    Uses Redis if available, falls back to in-memory dict.
    """

    def __init__(self):
        self._memory = {}
        self._redis = None
        self._use_redis = False
        self._try_connect_redis()

    def _try_connect_redis(self):
        try:
            import redis
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            self._redis = redis.from_url(redis_url, decode_responses=True, socket_timeout=2)
            self._redis.ping()
            self._use_redis = True
            print("[PERSISTENT MEMORY] Redis connected ✅")
        except Exception as e:
            self._use_redis = False
            print(f"[PERSISTENT MEMORY] Using in-memory fallback: {e}")

    def _get_patient(self, patient_id: str) -> dict:
        key = f"patient:{patient_id}"
        try:
            if self._use_redis:
                data = self._redis.get(key)
                return json.loads(data) if data else {}
            return self._memory.get(key, {})
        except Exception:
            return self._memory.get(key, {})

    def _save_patient(self, patient_id: str, data: dict):
        key = f"patient:{patient_id}"
        try:
            if self._use_redis:
                self._redis.setex(key, PATIENT_TTL, json.dumps(data))
            else:
                self._memory[key] = data
        except Exception:
            self._memory[key] = data

    def get_language(self, patient_id: str) -> str:
        return self._get_patient(patient_id).get("preferred_language", "en")

    def set_language(self, patient_id: str, language_code: str):
        data = self._get_patient(patient_id)
        data["preferred_language"] = language_code
        self._save_patient(patient_id, data)
        print(f"[PERSISTENT] Patient {patient_id} language set to {language_code}")

    def get_preferred_doctor(self, patient_id: str) -> str:
        return self._get_patient(patient_id).get("preferred_doctor", "")

    def add_appointment(self, patient_id: str, appointment: dict):
        data = self._get_patient(patient_id)
        history = data.get("appointment_history", [])
        history.append(appointment)
        if len(history) > 20:
            history = history[-20:]
        data["appointment_history"] = history
        if appointment.get("doctor_specialty"):
            data["preferred_doctor"] = appointment["doctor_specialty"]
        self._save_patient(patient_id, data)

    def get_appointment_history(self, patient_id: str) -> list:
        return self._get_patient(patient_id).get("appointment_history", [])

    def get_patient_summary(self, patient_id: str) -> str:
        data = self._get_patient(patient_id)
        if not data:
            return ""
        parts = []
        if data.get("preferred_language"):
            parts.append(f"Preferred language: {data['preferred_language']}")
        if data.get("preferred_doctor"):
            parts.append(f"Usually sees: {data['preferred_doctor']}")
        history = data.get("appointment_history", [])
        if history:
            last = history[-1]
            parts.append(f"Last appointment: {last.get('doctor_specialty','unknown')} on {last.get('date','unknown')}")
        if not parts:
            return ""
        return "Patient history: " + " | ".join(parts)

    def is_redis_active(self) -> bool:
        return self._use_redis


persistent_memory = PersistentMemory()