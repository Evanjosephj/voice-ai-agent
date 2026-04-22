import asyncio
import os
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

MOCK_CAMPAIGNS = [
    {
        "campaign_id": "C001",
        "type": "reminder",
        "patient_id": "patient-001",
        "patient_name": "Rajesh Kumar",
        "language": "en",
        "appointment_date": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
        "appointment_time": "10:30 AM",
        "doctor": "cardiologist",
        "status": "pending"
    },
    {
        "campaign_id": "C002",
        "type": "reminder",
        "patient_id": "patient-002",
        "patient_name": "Priya Sharma",
        "language": "hi",
        "appointment_date": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
        "appointment_time": "2:00 PM",
        "doctor": "dermatologist",
        "status": "pending"
    },
    {
        "campaign_id": "C003",
        "type": "followup",
        "patient_id": "patient-003",
        "patient_name": "Kavitha Rajan",
        "language": "ta",
        "appointment_date": (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d"),
        "appointment_time": "11:00 AM",
        "doctor": "general physician",
        "status": "pending"
    }
]

REMINDER_TEMPLATES = {
    "en": "Hello {name}, this is a reminder that you have an appointment with the {doctor} tomorrow at {time}. Would you like to confirm, reschedule, or cancel?",
    "hi": "नमस्ते {name}, यह आपको याद दिलाने के लिए है कि कल {time} बजे {doctor} के साथ आपका अपॉइंटमेंट है। क्या आप इसे कन्फर्म, रीशेड्यूल या कैंसल करना चाहते हैं?",
    "ta": "வணக்கம் {name}, நாளை {time} மணிக்கு {doctor} உடன் உங்கள் சந்திப்பு இருப்பதை நினைவூட்டுகிறோம். உறுதிப்படுத்த, மாற்ற அல்லது ரத்து செய்ய விரும்புகிறீர்களா?"
}

FOLLOWUP_TEMPLATES = {
    "en": "Hello {name}, we hope you are feeling better after your appointment with the {doctor}. Would you like to schedule a follow-up checkup?",
    "hi": "नमस्ते {name}, हम आशा करते हैं कि {doctor} के साथ आपकी अपॉइंटमेंट के बाद आप बेहतर महसूस कर रहे हैं। क्या आप फॉलो-अप चेकअप शेड्यूल करना चाहेंगे?",
    "ta": "வணக்கம் {name}, {doctor} உடனான சந்திப்பிற்குப் பிறகு நீங்கள் நலமாக இருக்கிறீர்கள் என்று நம்புகிறோம். தொடர்ச்சியான பரிசோதனை மேற்கொள்ள விரும்புகிறீர்களா?"
}


class OutboundCampaignScheduler:
    """
    Outbound campaign scheduler.
    Sends appointment reminders and follow-ups to patients.
    In production: integrates with telephony (Twilio/Plivo).
    """

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.campaigns = MOCK_CAMPAIGNS.copy()
        self.logs = []

    def start(self):
        self.scheduler.add_job(
            self.process_pending_campaigns,
            trigger=IntervalTrigger(seconds=60),
            id="campaign_processor",
            replace_existing=True
        )
        self.scheduler.start()
        print("[SCHEDULER] Outbound campaign scheduler started ✅")

    def stop(self):
        self.scheduler.shutdown()
        print("[SCHEDULER] Stopped")

    async def process_pending_campaigns(self):
        pending = [c for c in self.campaigns if c["status"] == "pending"]
        print(f"[SCHEDULER] Processing {len(pending)} pending campaigns...")
        for campaign in pending:
            await self.send_campaign(campaign)

    async def send_campaign(self, campaign: dict):
        try:
            lang = campaign.get("language", "en")
            campaign_type = campaign.get("type", "reminder")
            templates = REMINDER_TEMPLATES if campaign_type == "reminder" else FOLLOWUP_TEMPLATES
            template = templates.get(lang, REMINDER_TEMPLATES["en"])

            message = template.format(
                name=campaign.get("patient_name", "Patient"),
                doctor=campaign.get("doctor", "doctor"),
                time=campaign.get("appointment_time", "the scheduled time")
            )

            campaign["status"] = "sent"
            campaign["sent_at"] = datetime.now().isoformat()
            campaign["message"] = message

            self.logs.append({
                "campaign_id": campaign["campaign_id"],
                "patient_id": campaign["patient_id"],
                "type": campaign_type,
                "language": lang,
                "message": message,
                "sent_at": campaign["sent_at"],
                "status": "sent"
            })

            print(f"[CAMPAIGN] Sent {campaign_type} to {campaign['patient_name']} [{lang}]")
            print(f"[CAMPAIGN] Message preview: {message[:80]}...")

        except Exception as e:
            print(f"[CAMPAIGN ERROR] {campaign.get('campaign_id')}: {e}")
            campaign["status"] = "failed"

    def get_logs(self) -> list:
        return self.logs

    def get_status(self) -> dict:
        return {
            "total": len(self.campaigns),
            "sent": len([c for c in self.campaigns if c["status"] == "sent"]),
            "pending": len([c for c in self.campaigns if c["status"] == "pending"]),
            "failed": len([c for c in self.campaigns if c["status"] == "failed"]),
            "scheduler_running": self.scheduler.running
        }

    async def trigger_now(self):
        """Manually trigger - useful for testing"""
        print("[SCHEDULER] Manual trigger...")
        await self.process_pending_campaigns()


campaign_scheduler = OutboundCampaignScheduler()