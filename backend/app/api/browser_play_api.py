"""Play in browser in the Windows app: is the emulator there, add it, take it out."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from app.container import Container
from app.services.browser_play import PlayerError

from .bbs_api import is_admin
from .deps import get_container

router = APIRouter(tags=["browser play"], prefix="/api/browser-play")


def admin(request: Request, c: Container = Depends(get_container)) -> Container:
    if not is_admin(request.scope, c):
        raise HTTPException(403, "Add or remove browser play on the computer RetroPilot runs on.")
    return c


@router.get("", summary="Whether the browser emulator is there")
def status(c: Container = Depends(get_container)):
    return c.browser_play.status()


@router.post("", summary="Download the browser emulator (checked, only when a person asks)")
async def add(c: Container = Depends(admin)):
    try:
        return await c.browser_play.add()
    except PlayerError as exc:
        raise HTTPException(502, str(exc)) from exc


@router.delete("", summary="Remove the downloaded emulator")
async def remove(c: Container = Depends(admin)):
    return await c.browser_play.remove()


@router.get("/amiga", summary="Whether the Amiga emulator is there")
def amiga_status(c: Container = Depends(get_container)):
    return c.amiga_play.status()


@router.post("/amiga", summary="Download the Amiga emulator (checked, only when a person asks)")
async def amiga_add(c: Container = Depends(admin)):
    try:
        return await c.amiga_play.add()
    except PlayerError as exc:
        raise HTTPException(502, str(exc)) from exc


@router.delete("/amiga", summary="Remove the downloaded Amiga emulator")
async def amiga_remove(c: Container = Depends(admin)):
    return await c.amiga_play.remove()
