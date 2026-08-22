import asyncio
from datetime import datetime
from sqlalchemy.orm import selectinload
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.models import Report
from backend.crud import create_report, get_all_reports, get_report, get_events
from backend.db import get_db
from backend.streaming import run_agent_stream
from backend.auth import get_current_user
from backend.models import User

router = APIRouter()

class ResearchRequest(BaseModel):
    question:str

@router.post('/research')
async def start_research(
    body: ResearchRequest,
    db: AsyncSession = Depends(get_db),
    user:User=Depends(get_current_user)
):
    if not body.question.strip():
        return HTTPException(status_code=400,detail="question cannot be empty")
    
    report=await create_report(db,body.question,user.id)

    return StreamingResponse(
        run_agent_stream(report.id,body.question,db),
         media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/reports")
async def list_reports(db: AsyncSession = Depends(get_db),
                       user: User = Depends(get_current_user),):
    reports = await get_all_reports(db,user.id)
    return [
        {
            "id": r.id,
            "question": r.question,
            "confidence": r.confidence,
            "status": r.status,
            "revision_count": r.revision_count,
            "notes_count": r.notes_count,
            "duration_seconds": r.duration_seconds,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]

@router.get("/reports/{report_id}")
async def get_report_detail(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Report)
        .options(selectinload(Report.sources))
        .where(Report.id == report_id).
        where(Report.user_id == user.id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    events = await get_events(db, report_id)
    return {
        "id": report.id,
        "question": report.question,
        "draft": report.draft,
        "confidence": report.confidence,
        "confidence_reason": report.confidence_reason,
        "status": report.status,
        "revision_count": report.revision_count,
        "notes_count": report.notes_count,
        "duration_seconds": report.duration_seconds,
        "created_at": report.created_at.isoformat(),
        "sources": [
            {
                "url": s.url,
                "source_type": s.source_type,
                "quality": s.quality,
            }
            for s in report.sources
        ],
        "events": [
            {
                "message": e.message,
                "timestamp": e.created_at.isoformat(),
            }
            for e in events
        ],
    }

@router.get("/evals")
async def get_evals(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    reports = await get_all_reports(db, user.id)
    done = [r for r in reports if r.status == "done"]
    return {
        "total_runs": len(reports),
        "completed": len(done),
        "avg_confidence": round(
            sum(r.confidence for r in done) / len(done), 2
        ) if done else 0,
        "avg_duration_seconds": round(
            sum(r.duration_seconds for r in done) / len(done), 2
        ) if done else 0,
        "avg_revisions": round(
            sum(r.revision_count for r in done) / len(done), 2
        ) if done else 0,
        "runs": [
            {
                "id": r.id,
                "question": r.question[:60],
                "confidence": r.confidence,
                "duration_seconds": r.duration_seconds,
                "revision_count": r.revision_count,
                "notes_count": r.notes_count,
                "created_at": r.created_at.isoformat(),
            }
            for r in done
        ],
    }


