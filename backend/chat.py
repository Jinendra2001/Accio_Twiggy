import asyncio
import json
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from starlette.concurrency import run_in_threadpool

from backend.auth import Input, actor, bearer, decode
from backend.client import connect
from backend.db import conversations, engine
from backend.genie import Genie

router = APIRouter()


class Turn(Input):
    message: str = Field(min_length=1, max_length=500)


def load_state(uid):
    with engine.connect() as c:
        return c.scalar(select(conversations.c.state).where(conversations.c.user_id == uid)) or {}


def save_state(uid, state):
    with engine.begin() as c:
        stmt = insert(conversations).values(user_id=uid, state=state)
        c.execute(stmt.on_conflict_do_update(index_elements=["user_id"], set_={"state": state}))


async def stream(token, uid, text, transport):
    events = asyncio.Queue()

    async def generate():
        try:
            state = await run_in_threadpool(load_state, uid)
            async with connect(token, transport=transport) as session:
                genie = Genie(session, state, events.put)
                result = await genie.respond(text)
                await run_in_threadpool(save_state, uid, state)
            for chunk in result["text"].split(" "):
                await events.put({"type": "text", "value": chunk + " "})
                await asyncio.sleep(0.012)
            await events.put({"type": "done", "mode": "local", **result})
        except Exception:  # noqa: BLE001 - do not leak upstream credentials or internals
            await events.put(
                {
                    "type": "done",
                    "kind": "error",
                    "text": "I lost contact with a service. Check your cart before retrying.",
                }
            )
        finally:
            await events.put(None)

    task = asyncio.create_task(generate())
    try:
        while (event := await events.get()) is not None:
            yield "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


@router.post("/api/chat")
async def chat(
    request: Request,
    turn: Turn,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
):
    token = credentials.credentials
    return StreamingResponse(
        stream(
            token, decode(token), turn.message, getattr(request.app.state, "test_transport", None)
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.delete("/api/chat")
def reset_chat(uid: str = Depends(actor)):
    """Drop unconfirmed chat decisions. Keep the cart and stored orders."""
    with engine.begin() as c:
        c.execute(conversations.delete().where(conversations.c.user_id == uid))
    return {"reset": True}
