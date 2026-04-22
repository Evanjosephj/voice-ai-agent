import json
import time
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '..', '.env'))

SESSION_TTL = 3600      # 1 hour
HISTORY_MAX = 20        # Max messages per session

class SessionMemory:
    """
    Session memory manager.
    Uses Redis if available, falls back to in-memory dict.
    Stores conversation history for active sessions.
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
            print("[MEMORY] Redis connected ✅")
        except Exception as e:
            self._use_redis = False
            print(f"[MEMORY] Redis unavailable, using in-memory fallback: {e}")

    def get_history(self, session_id: str) -> list:
        key = f"session:history:{session_id}"
        try:
            if self._use_redis:
                data = self._redis.get(key)
                return json.loads(data) if data else []
            return self._memory.get(key, [])
        except Exception:
            return self._memory.get(key, [])

    def append_history(self, session_id: str, user_msg: str, agent_msg: str):
        key = f"session:history:{session_id}"
        history = self.get_history(session_id)
        history.append({"role": "user", "content": user_msg})
        history.append({"role": "assistant", "content": agent_msg})
        if len(history) > HISTORY_MAX:
            history = history[-HISTORY_MAX:]
        try:
            if self._use_redis:
                self._redis.setex(key, SESSION_TTL, json.dumps(history))
            else:
                self._memory[key] = history
        except Exception:
            self._memory[key] = history

    def clear_session(self, session_id: str):
        key = f"session:history:{session_id}"
        try:
            if self._use_redis:
                self._redis.delete(key)
        except Exception:
            pass
        self._memory.pop(key, None)

    def set_state(self, session_id: str, state: dict):
        key = f"session:state:{session_id}"
        try:
            if self._use_redis:
                self._redis.setex(key, SESSION_TTL, json.dumps(state))
            else:
                self._memory[key] = state
        except Exception:
            self._memory[key] = state

    def get_state(self, session_id: str) -> dict:
        key = f"session:state:{session_id}"
        try:
            if self._use_redis:
                data = self._redis.get(key)
                return json.loads(data) if data else {}
            return self._memory.get(key, {})
        except Exception:
            return self._memory.get(key, {})

    def is_redis_active(self) -> bool:
        return self._use_redis


session_memory = SessionMemory()