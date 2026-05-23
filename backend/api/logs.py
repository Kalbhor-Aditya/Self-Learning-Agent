import asyncio
import json
import logging
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from core.logging_setup import get_log_buffer, subscribe_to_logs, unsubscribe_from_logs

logger = logging.getLogger("api")
router = APIRouter(prefix="/api/logs")


@router.get("")
async def get_log_snapshot():
    return {"logs": get_log_buffer()}


@router.get("/stream")
async def stream_logs():
    """SSE endpoint — streams live log entries to the frontend."""
    q = subscribe_to_logs()

    async def generator():
        try:
            # Send existing buffer first
            for entry in get_log_buffer()[-50:]:
                yield f"data: {json.dumps(entry)}\n\n"

            while True:
                try:
                    entry = await asyncio.wait_for(q.get(), timeout=30.0)
                    yield f"data: {json.dumps(entry)}\n\n"
                except asyncio.TimeoutError:
                    yield "data: {\"type\":\"ping\"}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            unsubscribe_from_logs(q)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
