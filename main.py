import os
from fastapi import FastAPI
from dotenv import load_dotenv
from backend.routes.health import router as health_router
from backend.routes.websocket import router as ws_router

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))

app = FastAPI(title="Voice AI Agent - 2Care.ai", version="1.0.0")

app.include_router(health_router)
app.include_router(ws_router)


@app.on_event("startup")
async def startup():
    print("[STARTUP] Voice AI Agent starting...")
    try:
        from scheduler.appointment_engine.campaign_scheduler import campaign_scheduler
        campaign_scheduler.start()
        print("[STARTUP] Campaign scheduler started")
    except Exception as e:
        print(f"[STARTUP] Campaign scheduler failed: {e}")
    try:
        from memory.session_memory.session_memory import session_memory
        from memory.persistent_memory.persistent_memory import persistent_memory
        print(f"[STARTUP] Session memory: {'Redis' if session_memory.is_redis_active() else 'In-memory'}")
        print(f"[STARTUP] Persistent memory: {'Redis' if persistent_memory.is_redis_active() else 'In-memory'}")
    except Exception as e:
        print(f"[STARTUP] Memory init warning: {e}")
    print("[STARTUP] All systems ready")


@app.on_event("shutdown")
async def shutdown():
    try:
        from scheduler.appointment_engine.campaign_scheduler import campaign_scheduler
        campaign_scheduler.stop()
    except Exception:
        pass


@app.get("/campaigns/status")
async def campaign_status():
    from scheduler.appointment_engine.campaign_scheduler import campaign_scheduler
    return campaign_scheduler.get_status()


@app.get("/campaigns/logs")
async def campaign_logs():
    from scheduler.appointment_engine.campaign_scheduler import campaign_scheduler
    return {"logs": campaign_scheduler.get_logs()}


@app.post("/campaigns/trigger")
async def trigger_campaigns():
    from scheduler.appointment_engine.campaign_scheduler import campaign_scheduler
    await campaign_scheduler.trigger_now()
    return {"status": "triggered", "logs": campaign_scheduler.get_logs()}