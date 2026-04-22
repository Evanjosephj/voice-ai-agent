import os
import json
import time
from dotenv import dotenv_values
from groq import AsyncGroq
from agent.prompt.system_prompt import get_system_prompt
from agent.tools.appointment_tools import TOOL_DEFINITIONS

_env = dotenv_values(r"C:\projects\voice-ai-agent\.env")
os.environ.update(_env)

client = AsyncGroq(api_key=os.environ["GROQ_API_KEY"])

class LatencyLogger:
    def __init__(self):
        self.marks = {}
        self.start = time.time()

    def mark(self, label: str):
        self.marks[label] = round((time.time() - self.start) * 1000, 2)
        print(f"[LATENCY] {label}: {self.marks[label]}ms")

    def summary(self) -> dict:
        return self.marks

async def run_agent(
    transcript: str,
    language_code: str,
    session_history: list,
    patient_id: str = "guest"
) -> dict:
    logger = LatencyLogger()
    system_prompt = get_system_prompt(language_code)

    messages = [
        {"role": "system", "content": system_prompt}
    ] + session_history[-10:] + [
        {"role": "user", "content": transcript}
    ]

    tool_calls_made = []
    first_chunk_ms = None

    try:
        logger.mark("llm_start")

        stream = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
            max_tokens=250,
            temperature=0.2,
            stream=True
        )

        collected_content = ""
        collected_tool_calls = {}

        async for chunk in stream:
            delta = chunk.choices[0].delta

            if first_chunk_ms is None:
                first_chunk_ms = round((time.time() - logger.start) * 1000, 2)
                logger.mark("first_token")

            if delta.content:
                collected_content += delta.content

            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in collected_tool_calls:
                        collected_tool_calls[idx] = {"id": "", "name": "", "arguments": ""}
                    if tc.id:
                        collected_tool_calls[idx]["id"] = tc.id
                    if tc.function:
                        if tc.function.name:
                            collected_tool_calls[idx]["name"] += tc.function.name
                        if tc.function.arguments:
                            collected_tool_calls[idx]["arguments"] += tc.function.arguments

        logger.mark("llm_stream_complete")

        if collected_tool_calls:
            tool_calls_payload = [
                {"id": tc["id"], "type": "function", "function": {"name": tc["name"], "arguments": tc["arguments"]}}
                for tc in collected_tool_calls.values()
            ]
            messages.append({"role": "assistant", "content": collected_content or "", "tool_calls": tool_calls_payload})

            for tc in collected_tool_calls.values():
                fn_name = tc["name"]
                try:
                    fn_args = json.loads(tc["arguments"])
                except json.JSONDecodeError:
                    fn_args = {}

                print(f"[TOOL] {fn_name}({fn_args})")
                tool_calls_made.append({"tool": fn_name, "args": fn_args})
                tool_result = await mock_tool_handler(fn_name, fn_args, patient_id)
                messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(tool_result)})

            logger.mark("tools_done")

            stream2 = await client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                max_tokens=200,
                temperature=0.2,
                stream=True
            )

            agent_text = ""
            async for chunk in stream2:
                delta = chunk.choices[0].delta
                if delta.content:
                    agent_text += delta.content

            logger.mark("final_response_done")

        else:
            agent_text = collected_content
            logger.mark("direct_response_done")

        total_ms = round((time.time() - logger.start) * 1000, 2)
        print(f"[AGENT] First token: {first_chunk_ms}ms | Total: {total_ms}ms")

        return {
            "response": agent_text,
            "tool_calls": tool_calls_made,
            "latency_ms": total_ms,
            "first_token_ms": first_chunk_ms,
            "latency_breakdown": logger.summary(),
            "success": True
        }

    except Exception as e:
        print(f"[AGENT ERROR] {type(e).__name__}: {e}")
        total_ms = round((time.time() - logger.start) * 1000, 2)
        return {
            "response": "I am having trouble processing that. Could you please repeat?",
            "tool_calls": [],
            "latency_ms": total_ms,
            "first_token_ms": None,
            "latency_breakdown": logger.summary(),
            "success": False,
            "error": str(e)
        }

async def mock_tool_handler(fn_name: str, args: dict, patient_id: str) -> dict:
    if fn_name == "check_availability":
        return {"available_slots": ["10:30 AM", "2:00 PM", "4:30 PM"], "doctor": args.get("doctor_specialty"), "date": args.get("date")}
    elif fn_name == "book_appointment":
        return {"success": True, "appointment_id": "APT-001", "message": f"Appointment booked with {args.get('doctor_specialty')} on {args.get('date')} at {args.get('time_slot')}"}
    elif fn_name == "cancel_appointment":
        return {"success": True, "message": f"Appointment {args.get('appointment_id')} cancelled successfully"}
    elif fn_name == "reschedule_appointment":
        return {"success": True, "message": f"Appointment rescheduled to {args.get('new_date')} at {args.get('new_time_slot')}"}
    return {"error": "Unknown tool"}
