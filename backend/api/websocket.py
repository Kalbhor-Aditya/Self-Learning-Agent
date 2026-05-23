import asyncio
import json
import logging
import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from agent.graph import AgentGraph

logger = logging.getLogger("api")
router = APIRouter()

# Shared agent graph instance
_agent_graph: AgentGraph | None = None


def set_agent_graph(graph: AgentGraph):
    global _agent_graph
    _agent_graph = graph


@router.websocket("/ws/chat")
async def chat_websocket(ws: WebSocket, session_id: str | None = None):
    await ws.accept()
    # Use client-provided session_id (from localStorage) to preserve context across reconnects
    if not session_id:
        session_id = str(uuid.uuid4())
    logger.info(f"WebSocket connected: {session_id}")

    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await ws.send_json({"type": "error", "content": "Invalid JSON"})
                continue

            msg_type = msg.get("type")

            if msg_type == "chat":
                task = msg.get("content", "").strip()
                model_key = msg.get("model", "llama3.3-70b")
                personality = msg.get("personality", "focused")
                autonomy = msg.get("autonomy", 100)

                if not task:
                    await ws.send_json({"type": "error", "content": "Empty message"})
                    continue

                task_id = str(uuid.uuid4())
                logger.info(f"[WS] Task received: {task[:60]} (model={model_key}, mode={personality})")

                # Save user turn
                await ws.send_json({"type": "task_started", "task_id": task_id})

                def on_event(event: dict):
                    asyncio.create_task(ws.send_json(event))

                try:
                    await _agent_graph.run(
                        task=task,
                        session_id=session_id,
                        task_id=task_id,
                        model_key=model_key,
                        personality=personality,
                        autonomy_level=autonomy,
                        on_event=on_event,
                    )
                except Exception as e:
                    logger.error(f"[WS] Agent error: {e}", exc_info=True)
                    await ws.send_json({"type": "error", "content": str(e)})

            elif msg_type == "ping":
                await ws.send_json({"type": "pong"})

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
