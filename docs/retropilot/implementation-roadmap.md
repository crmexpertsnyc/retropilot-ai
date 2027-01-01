# Roadmap

Order matters more than dates. A phase starts when the one before it meets its exit rule.

| Phase | Content | Exit rule | State |
|---|---|---|---|
| 1 | C64 toolchain, first engine, tests, package | All milestone criteria below | Built; two criteria need a person |
| 2 | Fixes from playtests, high score on disk (built), level editor (built) | Free demo approved | In work |
| 3 | Lane game engine (built, on the owner's wish before the platformer; see [crm-the-game.md](crm-the-game.md)), platformer (built), puzzle (built in 0.28.0) | Same tests and gates as the first engine | Built; none of them was tried on a real C64 |
| 4 | First free demo on itch.io, uploaded by a person | 30 days of real numbers | Needs an account |
| 5 | Adventure engine (built, on the owner's wish), racing (built in 0.29.0); second and third game | Demo has shown interest | In work |
| 6 | Hosted service: accounts, plans, credits | Decision by the owner, security review | |
| 7 | Marketplace | Legal and tax advice, payment provider | |
| 8 | Collector editions, more platforms | A game that sells; quotes approved | |

## Getting a finished game out (asked for by the owner on 2026-12-29)

State: A is built and was started in VICE. B is built and tried on the simulator only; its goal needs a real C64 Ultimate. C is built, without
a picture model. D is built, without a real upload so far.

| # | Goal | There already | To build | Done when |
|---|---|---|---|---|
| A | **Save a game in several file formats** | PRG and D64 | D71 and D81, T64 and TAP for tape, CRT for cartridge. One list of formats on the game's page; one that a game can't use says why (size, saving scores) | Each file starts in VICE and plays; the build is the same bytes twice |
| B | **Copy a game to the C64 Ultimate** | "Start on my C64" runs a build from memory. A game in the library can be copied to a USB stick or drive of the Ultimate from its page | One button on the build: choose format and folder, copy, check the copy, start it if wished. Files with the same name are never replaced without asking | A game copied to a real C64 Ultimate starts from its own menu, without the computer |
| C | **Cover art from the description and the game** | Built in 0.27.0, by rules and without AI: up to eight suggestions, own text and picture, three sizes. A picture model is not built: the owner has not decided on one | Suggestions made from the description, the design and what is really in the program (rooms, people, colors, pictures from the test), in the sizes for itch.io, the library and a printed box. Several to choose from, own text and picture. By rules without AI; a picture model only when the owner sets one up, with the price shown first | A person chooses one; it shows nothing that is not in the game; its origin is in `PROVENANCE.json` |
| D | **Publish on itch.io** | The package, the text for the page and the steps to do it by hand | Connect an account once, see everything that will be sent, press Publish, later send updates. Uploads go through butler, itch.io's own tool. The page itself (text, price, cover) is made on itch.io if it has no way for programs to do it; this has to be checked first | The owner's first draft page holds the uploaded game, and it starts from there |

Rules for all four: nothing is uploaded or copied without a click by a person who sees what goes where. Publishing stays closed until the release
gates pass. The key for itch.io is kept like other secrets and never goes into a project, a log or a package. Files hold no ROM.

**Needed from the owner:** an itch.io account and its key (D), a try on the real C64 Ultimate (B), and the decision whether covers may use a paid
picture model (C). A and most of B and C can be built without them.

## Asked for by the owner on 2026-12-31

| Goal | State |
|---|---|
| **First-person maze shooter** as a kind of game in the Game Studio | Built in 0.39.0 (`engines/maze`), about 20 pictures a second; the [prototype](prototype-first-person/README.md) stays as a record |
| **A second weapon** in the 3D Studio | Built after 0.40.0, not released yet |
| **Shots** in the Racing Studio | Built after 0.40.0, not released yet |
| **Fuel** in the Racing Studio | Built after 0.40.0, not released yet |
| **Steps to the side** in the 3D Studio | Built after 0.40.0, not released yet |
| **Two players who take turns** in the 3D Studio | Built after 0.40.0, not released yet |
| **A time limit** in puzzle games | Built after 0.40.0, not released yet |
| **Teleporters** in puzzle games | Built after 0.40.0, not released yet |
| **A boss** in the 3D Studio | Built after 0.40.0, not released yet |
| **Hidden doors** in the 3D Studio | Built after 0.40.0, not released yet |
| **Super CRM Brothers on the C64 Ultimate**, with its extra memory | Lessons, questions and secret rooms are in the C64 game since 0.37.0, large pictures after each level (packed, so they need no extra memory) and special moves since 0.38.0, levels of 7 and 8 screens since 0.39.0; the rest is not built. The smaller CRM Quest: Pipeline Run runs on every C64 and is one click away since 0.37.0 |
| **Games for the C64 Ultimate** that use its speed and memory | Speed: built for the 3D Studio in 0.40.0, not tried on a real one. Memory: not built. First the limits have to be read on the owner's machine; it will be a separate choice, as such games don't run on a plain C64 |

## First milestone: how it is judged

1. A sentence gives a design a person can read, change and take back.
2. The build is repeatable: twice the same bytes.
3. The game starts, can be controlled and can be finished; every level is finite.
4. VICE passes on PAL and NTSC with pictures as evidence.
5. The build runs on a real C64 Ultimate and reports from there. **Open**
6. A person played it and found it good. **Open**
7. The package holds the game, manual, licenses, what was tested, and a store text.
8. AI costs are recorded and limited.

## First 90 days

| Days | Goal |
|---|---|
| 1 to 30 | Playtests on hardware, fixes, high score on disk, demo approved |
| 31 to 60 | Demo on itch.io; platformer engine started; level editor |
| 61 to 90 | Platformer engine through all gates; decide about a hosted service from real numbers |

A date never lowers a gate.

## Numbers to watch

Shown today: games, builds, failed builds, builds that passed VICE, ran on a real C64, playtests, approvals and AI costs. Downloads, sales
and conversion come when a real source reports them. Until then they are left out and not estimated.
Prices for plans are not set in the code. They should come from configuration in the hosted service, after costs are known.
