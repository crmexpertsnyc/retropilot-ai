"""Memory the console uses (Settings, Memory)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.container import Container

from .deps import get_container

router = APIRouter(tags=["system"], prefix="/api/memory")


@router.get("", summary="Memory the console uses now, and the last tidy-up")
async def memory(c: Container = Depends(get_container)):
    return c.memory.status()


@router.post("/free", summary="Drop what can be worked out again and give unused memory back to the system")
async def free(c: Container = Depends(get_container)):
    return c.memory.free()
