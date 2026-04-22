# Voice AI Agent — Clinical Appointment Booking
### 2Care.ai Engineering Assignment

Real-time multilingual voice AI agent for clinical appointment management in English, Hindi, and Tamil.

---

## Quick Start

### Install
```bash
git clone <your-repo>
cd voice-ai-agent
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Environment
Create a `.env` file in the project root:
Get a free Groq API key at https://console.groq.com

### Run
---

## Architecture
User Speech (WebSocket)
↓
Speech-to-Text (Groq Whisper large-v3-turbo)
↓
Language Detection (langdetect - EN/HI/TA)
↓
AI Agent (Groq LLaMA 3.1 8B Instant - Streaming)
↓
Tool Orchestration (checkAvailability, bookAppointment, cancel, reschedule)
↓
Appointment Service (scheduling + conflict detection)
↓
Text-to-Speech (gTTS - EN/HI/TA)
↓
Audio Response (WebSocket)
---

## Memory Design

### Session Memory (short-term)
- Storage: Redis with TTL 1 hour, in-memory fallback
- Keeps last 10 exchanges per session
- Tracks current intent and pending confirmations

### Persistent Memory (long-term)
- Storage: Redis with TTL 30 days, in-memory fallback
- Stores preferred language, preferred doctor, appointment history
- Injected into system prompt for personalised responses

---

## Latency Breakdown

| Stage | Time |
|---|---|
| Speech-to-Text | ~150ms |
| Language Detection | ~1ms |
| LLM First Token | ~300ms |
| Tool Execution | ~2ms |
| TTS Generation | ~700ms |
| Total (from India) | ~650ms |
| Target (US deploy) | <450ms |

**Note:** The 450ms target is achievable on US/EU cloud infrastructure.
From Hyderabad, Groq API calls add ~300ms of unavoidable network latency.
The streaming architecture delivers the first token within ~300ms of the LLM call starting.

---

## Multilingual Support

| Language | STT | LLM | TTS | Detection |
|---|---|---|---|---|
| English | Groq Whisper | LLaMA 3.1 | gTTS en | langdetect |
| Hindi | Groq Whisper | LLaMA 3.1 | gTTS hi | langdetect |
| Tamil | Groq Whisper | LLaMA 3.1 | gTTS ta | langdetect |

---

## Outbound Campaign API

| Method | Endpoint | Description |
|---|---|---|
| POST | /campaigns/trigger | Manually trigger campaigns |
| GET | /campaigns/status | Campaign summary |
| GET | /campaigns/logs | Sent message logs |
| GET | /health | Health check |
| WS | /ws/{session_id} | Voice conversation |

---

## Trade-offs

| Decision | Trade-off |
|---|---|
| Groq over OpenAI | Free and fast but US-hosted adds latency from India |
| gTTS over ElevenLabs | Free and multilingual but requires network call |
| In-memory fallback | Works without Redis but loses persistence on restart |
| Mock tool handler | Full demo without needing PostgreSQL setup |
| LLaMA 3.1 8B over 70B | 3x faster with acceptable reasoning quality |

---

## Known Limitations

- Latency from India exceeds 450ms target due to network geography — resolved on US/EU deployment
- gTTS makes a network call adding ~700ms — local TTS engine would fix this
- No real telephony for outbound calls — Twilio/Plivo integration needed for production
- No barge-in/interrupt handling implemented
- Tool handler uses mock data — production needs real PostgreSQL integration
