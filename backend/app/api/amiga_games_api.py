"""Amiga games: the list, and one click to add a title whose permission is proven. Also a title's rights tag."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.container import Container
from app.library.rights import Rights, rights_of, tagged
from app.models.db import Game
from app.services.amiga_games import AmigaGamesError
from app.services.imports import ImportError_

from .deps import get_container
from .platform_api import by_person

router = APIRouter(tags=["amiga"])


@router.get("/api/amiga-games", summary="Amiga games to add, buy or look at, each with its rights")
async def amiga_games(c: Container = Depends(get_container)):
    c.amiga_games.read_if_old()
    return c.amiga_games.catalog()


@router.post("/api/amiga-games/refresh", summary="Read itch.io's Amiga feeds now")
async def refresh_amiga_games(c: Container = Depends(get_container), _: str = Depends(by_person)):
    await c.amiga_games.refresh()
    return c.amiga_games.catalog()


@router.post("/api/amiga-games/{item_id}/add", summary="Add a freeware/licensed Amiga game to the library")
async def add_amiga_game(item_id: str, c: Container = Depends(get_container), source: str = Depends(by_person)):
    try:
        async with c.audit.action(source, "amiga.add", item_id) as rec:
            game_id = await c.amiga_games.add(item_id)
            rec.set_response({"gameId": game_id})
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except (AmigaGamesError, ImportError_) as exc:
        raise HTTPException(502 if isinstance(exc, AmigaGamesError) else 400, str(exc)) from exc
    return {"gameId": game_id}


class RightsBody(BaseModel):
    tag: Rights | None = Field(None, description="Empty: back to what the app works out by itself")
    url: str | None = Field(None, max_length=600)
    quote: str | None = Field(None, max_length=500)


@router.put("/api/games/{game_id}/rights", summary="Say what the rights of a title are")
async def set_rights(game_id: int, body: RightsBody, c: Container = Depends(get_container), _: str = Depends(by_person)):
    with c.sf() as s:
        g = s.get(Game, game_id)
        if g is None:
            raise HTTPException(404, "game not found")
        extra = dict(g.extra or {})
        now = extra.pop("rights", None) or {}
        proven = now.get("app") if now.get("mine") else now or None         # what the app proved is kept, to go back to
        if proven:
            extra["rights"] = proven
        if body.tag:
            proof = {"url": (body.url or "").strip() or None, "quote": body.quote} if body.url or body.quote else None
            try:
                extra["rights"] = {**tagged(body.tag, proof, "You chose this."), "mine": True, "app": proven}
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from exc
        g.extra = extra
        s.commit()
        return rights_of(g.extra)
