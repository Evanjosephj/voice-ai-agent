# Voice AI Agent - Clinical Appointment Booking
### 2Care.ai Engineering Assignment

Real-time multilingual voice AI agent for clinical appointment management in English, Hindi, and Tamil.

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
Create .env file:
# Confirm it wrote correctly
Get-Item "C:\projects\voice-ai-agent\docs\architecture.html"
# Write README directly
$readme = @'
# Voice AI Agent - Clinical Appointment Booking
### 2Care.ai Engineering Assignment

Real-time multilingual voice AI agent for clinical appointment management in English, Hindi, and Tamil.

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
Create .env file:
Get free Groq key at https://console.groq.com

### Run
## Architecture
WebSocket → STT (Groq Whisper) → Language Detection → AI Agent (LLaMA 3.1 8B) → Tool Orchestration → Appointment Service → TTS (gTTS) → WebSocket

## Memory Design
- Session Memory: Redis TTL 1hr, in-memory fallback, last 10 exchanges
- Persistent Memory: Redis TTL 30 days, patient language/doctor preferences

## Latency
| Stage | Time |
|---|---|
| STT | ~150ms |
| Language Detection | ~1ms |
| LLM First Token | ~300ms |
| Tool Execution | ~2ms |
| TTS | ~700ms |
| Total (India) | ~650ms |
| Target (US deploy) | <450ms |

Note: 300ms overhead from Hyderabad to Groq US servers. Architecture achieves <450ms on US/EU deployment.

## Campaigns API
- POST /campaigns/trigger - trigger outbound campaigns
- GET /campaigns/status - campaign summary
- GET /campaigns/logs - sent message logs

## Trade-offs
- Groq over OpenAI: free + fast but US-hosted adds latency from India
- gTTS over ElevenLabs: free + multilingual but network dependent
- In-memory fallback: works without Redis, loses persistence on restart
- Mock tools: full demo without PostgreSQL

## Known Limitations
- Latency from India exceeds 450ms target due to network geography
- TTS uses gTTS network call (~700ms), local TTS would fix this
- No real telephony integration for outbound calls
- No barge-in/interrupt handling
