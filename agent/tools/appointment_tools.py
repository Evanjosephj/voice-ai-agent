# Tool definitions for Groq/OpenAI function calling
# These tell the LLM what actions it can take

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check available appointment slots for a doctor on a given date",
            "parameters": {
                "type": "object",
                "properties": {
                    "doctor_specialty": {
                        "type": "string",
                        "description": "Doctor specialty e.g. cardiologist, dermatologist, general physician"
                    },
                    "date": {
                        "type": "string",
                        "description": "Date in YYYY-MM-DD format or relative like 'tomorrow', 'monday'"
                    }
                },
                "required": ["doctor_specialty", "date"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "book_appointment",
            "description": "Book a confirmed appointment for the patient",
            "parameters": {
                "type": "object",
                "properties": {
                    "doctor_specialty": {
                        "type": "string",
                        "description": "Doctor specialty"
                    },
                    "date": {
                        "type": "string",
                        "description": "Date in YYYY-MM-DD format"
                    },
                    "time_slot": {
                        "type": "string",
                        "description": "Time slot e.g. 10:30 AM"
                    },
                    "patient_id": {
                        "type": "string",
                        "description": "Patient ID"
                    }
                },
                "required": ["doctor_specialty", "date", "time_slot", "patient_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_appointment",
            "description": "Cancel an existing appointment",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {
                        "type": "string",
                        "description": "The appointment ID to cancel"
                    }
                },
                "required": ["appointment_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "reschedule_appointment",
            "description": "Reschedule an existing appointment to a new date and time",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {
                        "type": "string",
                        "description": "The appointment ID to reschedule"
                    },
                    "new_date": {
                        "type": "string",
                        "description": "New date in YYYY-MM-DD format"
                    },
                    "new_time_slot": {
                        "type": "string",
                        "description": "New time slot e.g. 2:00 PM"
                    }
                },
                "required": ["appointment_id", "new_date", "new_time_slot"]
            }
        }
    }
]

# Keep TOOLS as alias for backward compatibility
TOOLS = TOOL_DEFINITIONS
# Alias for import compatibility
TOOL_DEFINITIONS = TOOLS
