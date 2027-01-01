# Where a game can run

Every place a game can run is a `PlayTarget` (`backend/app/services/play_targets.py`):

| Target | What it is | How it starts |
|---|---|---|
| `c64u` | Your C64 Ultimate | `services/launcher.py`, step by step, over the documented REST API |
| `browser-c64` | The C64 emulator in the browser | Names the page that plays it |
| `browser-amiga` | The Amiga emulator in the browser | Names the page that plays it |

A target says whether it can run a game (`why_not`), whether it is ready now (`state`) and starts it (`start`). `insert_disk` changes
the disk without a restart. The Play button, the command bar, AI agents, cards, the stick list and the program on the C64 all start
library games on the C64 through `c64u`. Games that are only on the C64's stick go straight to the launcher.

* The C64 target checks the connection first. When the C64 is off, nothing is sent and no file is downloaded for it.
* The browser targets never ask the C64, so they work when it is off, and with the AI turned off.
* `GET /api/games/{id}/targets` answers with each place, the reason when it can't be used, and the best one now.
  `POST /api/games/{id}/play` takes `"target": "c64u"` (the default, as before) or `"browser"`.

## Checklist for a real C64 Ultimate

**Not yet done on real hardware.** The tests use a simulated C64. Allow about 15 minutes. You need one game that is a single PRG file and
one D64 game with two or more disks, both in your library. Nothing here changes settings or flash. Save your work on the C64 first, because
starting a game replaces what is running.

| # | Do this | It is right when |
|---|---|---|
| 1 | C64 on, app open. Look at the top left of the page | It shows your C64 and a green dot |
| 2 | Open the PRG game, press **Play on my C64** | The game runs on the TV. The app opens C64 Screen and says *done* |
| 3 | Open the disk game with disk 1 chosen, press **Play on my C64** | The C64 resets, loads and starts the game. With a TeensyROM, the app tells you which key to press |
| 4 | When the game asks for disk 2, press **Next disk** on C64 Screen, then the key the game asks for | The game goes on **without a reset** |
| 5 | Start either game again and press **Stop** while it says *running* | The app says *canceled*, and a new start works |
| 6 | Switch the C64 off, wait 30 seconds, open the PRG game | **Play on my C64** is grey, with the reason below it |
| 7 | Press **Play in browser** with the C64 still off | The game plays in the browser |
| 8 | Switch the C64 on, wait up to a minute | The dot turns green by itself, the reason disappears, and step 2 works again |

If a step fails, write down its number and the text the app shows. The steps of a start, with the exact answer of the C64, are on
C64 Screen and under Troubleshooting.
