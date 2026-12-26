"""Tidy my games → my library. Like the report itself, for this computer or a signed-in device only."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.container import Container
from app.services.tidy_add import NotNow

from .deps import get_source
from .tidy_api import admin

router = APIRouter(tags=["tidy"], prefix="/api/tidy/library")


class AddBody(BaseModel):
    at: str = Field(..., max_length=60, description="The time of the report the numbers come from")
    ids: list[int] = Field(..., min_length=1, max_length=20_000)


@router.get("", summary="Which games of the report are in the library already, and which are not")
def plan(c: Container = Depends(admin)):
    return c.tidy_add.plan()


@router.get("/job", summary="How far adding is")
async def job(c: Container = Depends(admin)):
    return c.tidy_add.state


@router.post("", summary="Add the picked version of these games to the library (copies; the originals stay)")
async def add(body: AddBody, c: Container = Depends(admin), source: str = Depends(get_source)):
    try:
        async with c.audit.action(source, "tidy.add", None, {"games": len(body.ids)}):
            return c.tidy_add.start(body.at, body.ids)
    except NotNow as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/cancel", summary="Stop adding; what was added stays")
async def cancel(c: Container = Depends(admin)):
    c.tidy_add.cancel()
    return {"ok": True}
