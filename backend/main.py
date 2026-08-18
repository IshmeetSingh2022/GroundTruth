import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import router
from backend.db import init_db, get_db
from backend.crud import get_all_reports, update_report
from agent.graph import app as agent_app

async def resume_running_reports():
   
    async for db in get_db():
        reports = await get_all_reports(db)
        running = [r for r in reports if r.status == "running"]
        
        if not running:
            return
            
        print(f"Found {len(running)} interrupted report(s) — resuming...")
        
        for report in running:
            config = {"configurable": {"thread_id": str(report.id)}}
            
           
            checkpoint = agent_app.checkpointer.get(config)
            
            if checkpoint:
                print(f"Resuming report {report.id}: {report.question[:50]}")
                # Background mein resume karo
                asyncio.create_task(
                    _resume_report(report.id, config, db)
                )
            else:
                
                await update_report(db, report.id, status="error")
                print(f"Report {report.id} — no checkpoint found, marked as error")

async def _resume_report(report_id: int, config: dict, db):
    """Agent ko resume karo last checkpoint se"""
    from backend.streaming import run_agent_stream
    try:
       
        async for _ in agent_app.astream(None, config, stream_mode="values"):
            pass
        await update_report(db, report_id, status="done")
        print(f"Report {report_id} resumed successfully ✅")
    except Exception as e:
        await update_report(db, report_id, status="error")
        print(f"Report {report_id} resume failed: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await resume_running_reports() 
    yield

app = FastAPI(
    title="GroundTruth API",
    description="Multi-agent research system",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.get("/health")
async def health():
    return {"status": "ok"}