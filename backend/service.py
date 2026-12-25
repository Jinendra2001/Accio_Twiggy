"""One typed operation registry for both transports."""

from collections.abc import Callable
from dataclasses import dataclass
from inspect import signature

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from backend.auth import Input, actor
from backend.db import engine, users

router = APIRouter(prefix="/api/tools")


@dataclass
class Operation:
    run: Callable
    args: type[Input]
    result: type[BaseModel]
    writes: bool


operations: dict[str, Operation] = {}


def invoke(name: str, uid: str, params: dict) -> BaseModel:
    op = operations[name]
    args = op.args.model_validate(params)
    with engine.begin() as conn:
        query = select(users).where(users.c.id == uid)
        user = conn.execute(query.with_for_update() if op.writes else query).first()
        if user is None:
            raise HTTPException(401, "Unknown session")
        return op.result.model_validate(op.run(conn, user, args))


def operation(*, writes=False):
    def decorate(fn):
        sig = signature(fn)
        op = Operation(fn, sig.parameters["args"].annotation, sig.return_annotation, writes)
        name = fn.__name__
        operations[name] = op

        def endpoint(params: op.args, uid: str = Depends(actor)):
            return invoke(name, uid, params.model_dump(exclude_unset=True))

        router.add_api_route(
            "/" + name,
            endpoint,
            name=name,
            methods=["POST"],
            response_model=op.result,
            description=fn.__doc__,
        )
        return fn

    return decorate
