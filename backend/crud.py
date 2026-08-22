from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.models import Report, Source, RunEvent



async def create_report(db: AsyncSession, question: str, user_id: int):
    report = Report(question=question, status="running", user_id=user_id)
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return report


async def get_report(db: AsyncSession, report_id: int, user_id: int):
    result = await db.execute(
        select(Report)
        .where(Report.id == report_id)
        .where(Report.user_id == user_id)  
    )
    return result.scalar_one_or_none()


async def get_all_reports(db: AsyncSession,user_id:int) -> list[Report]:
    result = await db.execute(
        select(Report).
        where(Report.user_id == user_id).
        order_by(Report.created_at.desc())
    )
    return result.scalars().all()


async def update_report(db: AsyncSession, report_id: int, **kwargs) -> Report:
    report = await db.get(Report, report_id)
    for key, value in kwargs.items():
        setattr(report, key, value)
    
    return report




async def save_sources(db: AsyncSession, report_id: int, notes: list) -> None:
    seen_urls = set()
    for n in notes:
        if n["source_url"] not in seen_urls:
            seen_urls.add(n["source_url"])
            db.add(Source(
                report_id=report_id,
                url=n["source_url"],
                source_type=n["source_type"],
                quality=n["quality"],
            ))
   

 


async def add_event(db: AsyncSession, report_id: int, message: str) -> None:
    db.add(RunEvent(report_id=report_id, message=message))
    await db.commit()


async def get_events(db: AsyncSession, report_id: int) -> list[RunEvent]:
    result = await db.execute(
        select(RunEvent)
        .where(RunEvent.report_id == report_id)
        .order_by(RunEvent.created_at)
    )
    return result.scalars().all()

async def get_all_running_reports(db: AsyncSession) -> list[Report]:
    result = await db.execute(
        select(Report)
        .where(Report.status == "running")  
     
    )
    return result.scalars().all()