# Command Center: contract

No Command Center code or API was available, so nothing is connected and no API was made up. RetroPilot works fully without it. The seam is
`backend/app/gamestudio/command_center.py`: one class with one method, `report(event)`. Until an adapter exists it does nothing.

## What RetroPilot offers

Reading: `GET /api/gamestudio` (games, stages, numbers, agents with health, version and limits) and `GET /api/gamestudio/games/{id}`.
They follow the app's normal sign-in.

Events (contract 1): `project.created`, `build.finished`, `test.finished`, `hardware.finished`, `release.approved`.

```json
{"contract": 1, "app": "retropilot", "kind": "test.finished", "project": "0a1b2c3d4e5f", "stage": "TEST", "usd": 0.014,
 "test": "logic", "ok": true, "version": 3}
```

An event holds no design text, no source and no names of people. A failing adapter never stops the studio.

## Rules

- The Command Center gets reports. It can't start agents, approve or publish.
- Agents, limits and the stop switch stay in RetroPilot; there is no second agent management.
- Its address and key belong in settings, never in code.

## Needed to connect it

The address, the way to sign in, the format it takes, and what it does with an event it does not know.
