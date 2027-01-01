"""🕹 Game Studio. Everything that changes something is for a person: an AI agent can look, not decide."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel, Field

from app.container import Container
from app.gamestudio.agents import AgentStopped
from app.gamestudio.picture import MOST_BYTES
from app.gamestudio.spec import Mood
from app.services.ask import AskError
from app.services.gamestudio import GameStudio

from .bbs_api import is_admin
from .deps import get_container
from .platform_api import by_person

router = APIRouter(prefix="/api/gamestudio", tags=["game studio"])


def studio(c: Container = Depends(get_container)) -> GameStudio:
    if not c.gamestudio.enabled:
        raise HTTPException(409, "The Game Studio is switched off.")
    return c.gamestudio


def person(s: GameStudio = Depends(studio), _: str = Depends(by_person)) -> GameStudio:
    return s


def owner(request: Request, c: Container = Depends(get_container), s: GameStudio = Depends(person)) -> GameStudio:
    if not is_admin(request.scope, c):
        raise HTTPException(
            403,
            "Approving and publishing need the console password: set one in Settings → Phones and password, "
            "or use this on the console's own computer.",
        )
    return s


async def _picture(request: Request) -> bytes:
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > MOST_BYTES:
            raise HTTPException(413, "The file is too large. Use a picture of at most 5 MB.")
    return bytes(data)


async def _run(work) -> Any:  # noqa: ANN001
    try:
        return await work
    except (AgentStopped, AskError) as exc:
        raise HTTPException(409, str(exc)) from exc


class TextBody(BaseModel):
    text: str = Field(min_length=3, max_length=30000)  # also a whole design document
    ai: bool = False


class NewBody(TextBody):
    """``studio`` or ``engine``: chosen by a person, and stronger than the words of the text."""

    studio: str = Field("", max_length=30)
    engine: str = Field("", max_length=40)
    sure: bool = False
    blank: bool = False


class VersionBody(BaseModel):
    version: int = Field(ge=1)


class TryBody(BaseModel):
    level: int = Field(ge=1, le=20)
    plan: list[dict[str, Any]] | None = Field(None, max_length=20)
    world: dict[str, Any] | None = None  # an adventure's unsaved rooms and story; its "levels" are rooms
    given: dict[str, int] | None = Field(None, max_length=250)  # what is different from a new game, only in this program


class ReviewBody(BaseModel):
    world: dict[str, Any] | None = None


class StepBody(ReviewBody):
    state: dict[str, Any] | None = None  # none: a new game
    move: list[str | int] | None = Field(None, max_length=3)  # verb, thing, other thing; or "say" and the answer


class ProposalBody(BaseModel):
    text: str = Field(min_length=3, max_length=30000)
    kind: Literal["auto", "outline", "whole", "draft", "change", "explain"] = "auto"
    outline: dict[str, Any] | None = None  # for "draft": the plan, perhaps changed by a person
    after: str = Field("", max_length=8)  # the proposal whose question this answers


class PickBody(BaseModel):
    changes: list[int] | None = Field(None, max_length=60)  # none: all


class PublishBody(BaseModel):
    page: str = Field(min_length=100, max_length=3_000_000)  # the whole game, one HTML file
    game: str = Field(pattern=r"^[a-z0-9-]{1,60}$")
    target: str = Field(min_length=1, max_length=130)  # Vercel: name of the project. itch.io: account/game
    agreed: bool = False  # a person read what goes where, and said yes


class TitleBody(BaseModel):
    title: str = Field(max_length=40)


class ControlBody(BaseModel):
    stopped: bool | None = None
    agent: str | None = Field(None, max_length=30)
    on: bool = True


class PlaytestBody(BaseModel):
    verdict: Literal["good", "bad"]
    target: str = Field(max_length=30)
    serious: bool = False
    minutes: int = Field(0, ge=0, le=600)
    notes: str = Field("", max_length=2000)


class PackageBody(BaseModel):
    version: str = Field("1.0.0", max_length=11)
    source: bool = True


@router.get("", summary="Games, engines, agents and real numbers; {enabled: false} when it is switched off")
def overview(c: Container = Depends(get_container)):
    return {"enabled": True, **c.gamestudio.overview()} if c.gamestudio.enabled else {"enabled": False}


@router.post("/games", summary="A new game from a sentence")
async def create(body: NewBody, s: GameStudio = Depends(person)):
    return await _run(s.create(body.text, body.ai, body.studio, body.engine, body.sure, body.blank))


@router.post("/match", summary="What kinds of games a text sounds like. Nothing is made")
def match(body: TextBody, s: GameStudio = Depends(studio)):
    return {"matches": s.match(body.text)}


@router.post("/examples/{engine}", summary="Open a finished game that comes with RetroPilot, by its id, built and ready to play")
async def example(engine: str, s: GameStudio = Depends(person)):
    return await _run(s.open_example(engine))


@router.put("/agents", summary="Stop all agents, or switch one on or off")
def control(body: ControlBody, s: GameStudio = Depends(person)):
    return s.agents.set_control(body.stopped, body.agent, body.on)


@router.get("/games/{pid}", summary="One game: versions, builds, evidence and what is still open")
def one(pid: str, s: GameStudio = Depends(studio)):
    return s.get(pid)


@router.post("/games/{pid}/change", summary="Change the design with a sentence; adds a version")
async def change(pid: str, body: TextBody, s: GameStudio = Depends(person)):
    return await _run(s.change(pid, body.text, body.ai))


@router.put("/games/{pid}/design", summary="Change fields of the design; adds a version")
async def edit(pid: str, body: dict[str, Any], base: int | None = Query(None, ge=1), s: GameStudio = Depends(person)):
    return await s.edit(pid, body, base)


@router.post("/games/{pid}/logo", summary="The maker's logo from an image file (the body of the request); adds a version")
async def set_logo(pid: str, request: Request, white: bool = False, s: GameStudio = Depends(person)):
    return await s.set_logo(pid, await _picture(request), white)


class CoverBody(BaseModel):
    picture: str = Field(max_length=60)
    layout: str = Field(max_length=20)
    line: str = Field("", max_length=48)


@router.get("/games/{pid}/covers", summary="Covers made from the game's own pictures, to choose from. No AI")
def covers(pid: str, s: GameStudio = Depends(studio)):
    return s.covers(pid)


@router.get("/games/{pid}/cover.png", summary="A cover, or the chosen one, for itch.io, the library or a printed box")
def cover(
    pid: str,
    picture: str = Query("", max_length=60),
    layout: str = Query("classic", max_length=20),
    line: str = Query("", max_length=48),
    size: Literal["itch", "library", "box"] = "itch",
    download: bool = False,
    s: GameStudio = Depends(studio),
):
    data = s.cover(pid, {"picture": picture, "layout": layout, "line": line} if picture else None, size)
    head = {"Cache-Control": "private, no-cache"}
    if download:
        head["Content-Disposition"] = f'attachment; filename="cover-{size}.png"'
    return Response(data, media_type="image/png", headers=head)


@router.put("/games/{pid}/cover", summary="Choose a cover; it goes into the package and to the game in the library")
async def set_cover(pid: str, body: CoverBody, s: GameStudio = Depends(person)):
    return await s.set_cover(pid, body.model_dump())


@router.delete("/games/{pid}/cover", summary="Back to the cover that is made automatically")
async def no_cover(pid: str, s: GameStudio = Depends(person)):
    return await s.set_cover(pid, None)


@router.post("/games/{pid}/cover/picture", summary="The maker's own picture for a cover (the body of the request)")
async def own_cover(pid: str, request: Request, s: GameStudio = Depends(person)):
    return await s.own_cover(pid, await _picture(request))


@router.get("/games/{pid}/drawings", summary="The game's pictures as rows of dots, and its colors, for the editor")
def drawings(pid: str, s: GameStudio = Depends(studio)):
    return s.drawings(pid)


@router.get("/tunes", summary="The notes of a tune by its number and mood, to listen to it before choosing it")
def tune(seed: int = Query(ge=0, le=0xFFFFFFFE), mood: Mood = "heroic", s: GameStudio = Depends(studio)):
    return s.tune(seed, mood)


class CopyBody(BaseModel):
    template: bool = False


@router.post("/level-picture", summary="An image file (the body of the request) as a picture for after a level; stores nothing")
async def level_picture(request: Request, s: GameStudio = Depends(person)):
    return await s.level_picture(await _picture(request))


@router.post("/games/{pid}/copy", summary="A new game that begins with the design of this one, or only with its rules and levels")
async def copy(pid: str, body: CopyBody | None = None, s: GameStudio = Depends(person)):
    return await _run(s.copy(pid, bool(body and body.template)))


@router.get("/games/{pid}/logo.png", summary="The logo as the C64 shows it")
def logo(pid: str, s: GameStudio = Depends(studio)):
    return Response(s.logo(pid), media_type="image/png", headers={"Cache-Control": "private, no-cache"})


@router.post("/games/{pid}/try", summary="A program that begins at one level, to try it, also before the levels are saved")
async def try_level(pid: str, body: TryBody, s: GameStudio = Depends(person)):
    return await _run(s.try_level(pid, body.level, body.plan, body.world, body.given))


@router.post("/games/{pid}/review", summary="An adventure looked over without building it: faults, sizes, the story")
async def review(pid: str, body: ReviewBody, s: GameStudio = Depends(person)):
    return await _run(s.review(pid, body.world))


@router.post("/games/{pid}/step", summary="One step through the story of an adventure from any state. Nothing is stored")
async def step(pid: str, body: StepBody, s: GameStudio = Depends(person)):
    return await _run(s.step(pid, body.world, body.state, body.move))


@router.api_route("/games/{pid}/try.prg", methods=["GET", "HEAD"], include_in_schema=False)
def tried(pid: str, s: GameStudio = Depends(studio)):
    return FileResponse(s.tried(pid), media_type="application/octet-stream", headers={"Cache-Control": "private, no-cache"})


@router.get("/games/{pid}/ai", summary="What a model suggested for this game")
def proposals(pid: str, s: GameStudio = Depends(studio)):
    return s.proposals.all(pid)


@router.post("/games/{pid}/ai", status_code=202, summary="Ask a model for an outline, a story, a change or an explanation")
async def propose(pid: str, body: ProposalBody, s: GameStudio = Depends(person)):
    try:
        return s.proposals.start(pid, body.text, body.kind, body.outline, body.after)
    except AgentStopped as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/games/{pid}/ai/{ident}", summary="One suggestion: its state, its changes and what they do")
def proposal(pid: str, ident: str, s: GameStudio = Depends(studio)):
    return s.proposals.one(pid, ident)


@router.post("/games/{pid}/ai/{ident}/look", summary="What some of the changes would do. Nothing is stored")
async def look(pid: str, ident: str, body: PickBody, s: GameStudio = Depends(person)):
    return await s.proposals.look(pid, ident, body.changes)


@router.post("/games/{pid}/ai/{ident}/accept", summary="Accept a suggestion, or some of its changes; adds a version")
async def accept(pid: str, ident: str, body: PickBody, s: GameStudio = Depends(person)):
    return await s.proposals.accept(pid, ident, body.changes)


@router.post("/games/{pid}/ai/{ident}/{what}", summary="Stop the work, put a suggestion aside, or fit it to a newer version")
async def decide(pid: str, ident: str, what: Literal["stop", "reject", "fit"], s: GameStudio = Depends(person)):
    if what == "reject":
        return s.proposals.reject(pid, ident)
    return await (s.proposals.stop(pid, ident) if what == "stop" else s.proposals.fit(pid, ident))


@router.post("/games/{pid}/revert", summary="Go back to an older design; adds a version")
async def revert(pid: str, body: VersionBody, s: GameStudio = Depends(person)):
    return await s.revert(pid, body.version)


@router.post("/games/{pid}/approve-design", summary="A person approves the design, so it can be built")
async def approve_design(pid: str, body: VersionBody, s: GameStudio = Depends(person)):
    return await s.approve_design(pid, body.version)


@router.post("/games/{pid}/name-checked", summary="A person checked the title for trademarks")
async def name_checked(pid: str, body: TitleBody, s: GameStudio = Depends(owner)):
    return await s.name_checked(pid, body.title)


@router.post("/games/{pid}/builds", summary="Build the approved design (PRG and D64)")
async def build(pid: str, s: GameStudio = Depends(person)):
    return await _run(s.build(pid))


@router.post("/games/{pid}/builds/{bid}/test/{kind}", summary="Test a build: logic, emulator-pal or emulator-ntsc")
async def test(pid: str, bid: str, kind: str, s: GameStudio = Depends(person)):
    return await _run(s.test(pid, bid, kind))


@router.post("/games/{pid}/builds/{bid}/hardware", summary="Start a build on the C64 and read its report (stops what runs there)")
async def hardware(pid: str, bid: str, s: GameStudio = Depends(person)):
    return await _run(s.on_hardware(pid, bid))


@router.post("/games/{pid}/builds/{bid}/playtest", summary="What a person thought after playing")
async def playtest(pid: str, bid: str, body: PlaytestBody, s: GameStudio = Depends(person)):
    return await s.playtest(pid, bid, body.verdict, body.target, body.serious, body.minutes, body.notes)


@router.post("/games/{pid}/builds/{bid}/approve", summary="Approve a build for release; refused while a gate is open")
async def approve(pid: str, bid: str, s: GameStudio = Depends(owner)):
    return await s.approve_release(pid, bid)


@router.post("/games/{pid}/builds/{bid}/package", summary="Make the release ZIP (a draft until approved). Nothing is uploaded")
async def package(pid: str, bid: str, body: PackageBody, s: GameStudio = Depends(person)):
    return await _run(s.package(pid, bid, body.version, body.source))


@router.post("/games/{pid}/builds/{bid}/library", summary="Add a build to the library, to play it in the browser")
async def library(pid: str, bid: str, s: GameStudio = Depends(person)):
    return await s.to_library(pid, bid)


@router.post("/games/{pid}/builds/{bid}/editor", summary="Copy the source into Byte School")
def editor(pid: str, bid: str, s: GameStudio = Depends(person)):
    return s.to_editor(pid, bid)


@router.get("/games/{pid}/builds/{bid}/formats", summary="Kinds of files this build can be had as, and why not")
def formats(pid: str, bid: str, s: GameStudio = Depends(studio)):
    return {"formats": s.formats(pid, bid)}


@router.get("/games/{pid}/builds/{bid}/as/{kind}", summary="The build as PRG, D64, D71, D81, T64, TAP or CRT")
def made(pid: str, bid: str, kind: str, s: GameStudio = Depends(studio)):
    name, data = s.made(pid, bid, kind)
    return Response(
        data, media_type="application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{name}"'}
    )


@router.get("/games/{pid}/builds/{bid}/web", summary="The build as one web page that plays it, also on a phone")
def web_page(pid: str, bid: str, s: GameStudio = Depends(studio)):
    return HTMLResponse(s.web_page(pid, bid), headers={"Cache-Control": "no-store"})


@router.get("/games/{pid}/builds/{bid}/files/{name:path}", summary="A file of a build")
def file(pid: str, bid: str, name: str, s: GameStudio = Depends(studio)):
    path, kind = s.file(pid, bid, name)
    return FileResponse(
        path, media_type=kind, filename=path.name, content_disposition_type="inline" if kind == "image/png" else "attachment"
    )


# ------------------------------------------------------------------ finished browser games on the web
@router.get("/web/places", summary="Where browser games can be published, and where they already are")
def web_places(request: Request, _: GameStudio = Depends(studio), c: Container = Depends(get_container)):
    return {**c.web_publish.places(), "allowed": is_admin(request.scope, c)}


@router.post("/web/publish/{place}", summary="Publish a browser game in the owner's own account")
async def web_publish(
    place: Literal["itch", "vercel"], body: PublishBody, _: GameStudio = Depends(owner), c: Container = Depends(get_container)
):
    if not body.agreed:
        raise HTTPException(400, "Publishing needs your yes.")
    return await c.web_publish.publish(place, body.game, body.target, body.page)
