import asyncio
import json
import time
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from agent.graph import app
from backend.crud import add_event, save_sources, update_report


async def run_agent_stream(report_id: int, question: str, db: AsyncSession):

    initial = {
        "question": question,
        "notes": [],
        "log": [],
        "draft": "",
        "critique": "",
        "revision_count": 0,
        "targets": [],
    }

    
    config = {"configurable": {"thread_id": str(report_id)}}

    start_time = time.time()
    final_state = None
    seen_logs = 0

    try:
        for update in app.stream(initial, config, stream_mode="values"):
                                    
            new_logs = update.get("log", [])

            for line in new_logs[seen_logs:]:
                event = {
                    "type": "log",
                    "message": line,
                    "timestamp": datetime.utcnow().isoformat(),
                }

                await add_event(db, report_id, line)
                yield f"data: {json.dumps(event)}\n\n"
                await asyncio.sleep(0)

            seen_logs = len(new_logs)
            final_state = update

        if final_state:
            duration = time.time() - start_time
            notes = final_state.get("notes", [])

            try:
                async with db.begin():
                    await save_sources(db, report_id, notes)
                    await update_report(
                        db,
                        report_id,
                        status="done",
                        draft=final_state.get("draft", ""),
                        confidence=final_state.get("confidence", 0.0),
                        confidence_reason=final_state.get("confidence_reason", ""),
                        revision_count=final_state.get("revision_count", 0),
                        notes_count=len(notes),
                        duration_seconds=round(duration, 2),
                    )

            except Exception as e:
                await update_report(db, report_id, status="error")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
                return

            yield f"data: {json.dumps({
                'type': 'done',
                'report_id': report_id,
                'confidence': final_state.get('confidence', 0.0),
                'confidence_reason': final_state.get('confidence_reason', ''),
                'draft': final_state.get('draft', '')
            })}\n\n"

    except Exception as e:
        await update_report(db, report_id, status="error")
        error_event = {
            "type": "error",
            "message": str(e),
        }
        yield f"data: {json.dumps(error_event)}\n\n"