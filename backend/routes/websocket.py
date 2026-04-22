import time
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from services.speech_to_text.whisper_stt import transcribe_audio
from services.language_detection.detector import detect_language
from agent.reasoning.agent import run_agent

router = APIRouter()

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await websocket.accept()
    print(f"[WS] Client connected: session_id={session_id}")

    # In-memory session history (last 10 exchanges only = fewer tokens = faster)
    session_history = []

    try:
        while True:
            message = await websocket.receive()
            pipeline_start = time.time()

            # ----------------------------------------------------------------
            # INPUT: Audio bytes or text (for testing)
            # ----------------------------------------------------------------
            if "bytes" in message and message["bytes"]:
                stt_start = time.time()
                stt_result = await transcribe_audio(message["bytes"])
                transcript = stt_result["text"]
                stt_latency = stt_result["latency_ms"]
                print(f"[STT] '{transcript}' | {stt_latency}ms")

            elif "text" in message and message["text"]:
                try:
                    data = json.loads(message["text"])
                    transcript = data.get("content", "")
                except json.JSONDecodeError:
                    transcript = message["text"]
                stt_latency = 0.0
                print(f"[TEXT INPUT] '{transcript}'")

            else:
                continue

            if not transcript.strip():
                continue

            # ----------------------------------------------------------------
            # LANGUAGE DETECTION (fast - ~1ms)
            # ----------------------------------------------------------------
            lang_result = detect_language(transcript)
            language_code = lang_result["code"]
            print(f"[LANG] {lang_result['name']} | confident={lang_result['confident']}")

            # ----------------------------------------------------------------
            # LLM AGENT (streaming for low latency)
            # ----------------------------------------------------------------
            agent_result = await run_agent(
                transcript=transcript,
                language_code=language_code,
                session_history=session_history,
                patient_id=f"patient-{session_id}"
            )

            # ----------------------------------------------------------------
            # SESSION MEMORY - keep last 10 exchanges
            # ----------------------------------------------------------------
            session_history.append({"role": "user", "content": transcript})
            session_history.append({"role": "assistant", "content": agent_result["response"]})
            if len(session_history) > 20:
                session_history = session_history[-20:]

            # ----------------------------------------------------------------
            # LATENCY SUMMARY
            # ----------------------------------------------------------------
            total_pipeline_ms = round((time.time() - pipeline_start) * 1000, 2)
            first_token_ms = agent_result.get("first_token_ms")

            meets_target = (first_token_ms or total_pipeline_ms) < 450

            print(f"[PIPELINE LATENCY]")
            print(f"  STT        : {stt_latency}ms")
            print(f"  Agent      : {agent_result['latency_ms']}ms")
            print(f"  First token: {first_token_ms}ms")
            print(f"  Total      : {total_pipeline_ms}ms")
            print(f"  Target <450ms: {'✅ MET' if meets_target else '❌ MISSED'}")

            # ----------------------------------------------------------------
            # SEND RESPONSE
            # ----------------------------------------------------------------
            response_payload = {
                "session_id": session_id,
                "transcript": transcript,
                "language": lang_result,
                "agent_response": agent_result["response"],
                "tool_calls": agent_result["tool_calls"],
                "latency": {
                    "stt_ms": stt_latency,
                    "agent_ms": agent_result["latency_ms"],
                    "first_token_ms": first_token_ms,
                    "total_pipeline_ms": total_pipeline_ms,
                    "meets_450ms_target": meets_target,
                    "breakdown": agent_result.get("latency_breakdown", {})
                },
                "success": agent_result["success"]
            }

            await websocket.send_text(json.dumps(response_payload, ensure_ascii=False))

    except WebSocketDisconnect:
        print(f"[WS] Client disconnected: session_id={session_id}")
    except Exception as e:
        print(f"[WS ERROR] {e}")
        try:
            await websocket.send_text(json.dumps({"error": str(e)}))
        except Exception:
            pass