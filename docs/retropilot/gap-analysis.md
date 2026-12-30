# Gap analysis

What stands between today and the goal, with the size of the work. S is days, M is weeks, L is months, for a small team.

| Gap | Size | Risk | Depends on |
|---|---|---|---|
| Proof on real hardware | S | The game may show faults VICE hides | A person with a C64 Ultimate |
| High score on disk | Done | Built and tried in VICE; not on a real drive | |
| Level and wave editor | Done | On the Game Studio page. No landscape, no paths drawn by hand | |
| Scrolling platform games | M to L | The first platformer engine (built) changes screens at the side | Verdict of a player on the first one |
| Puzzle, adventure and racing engines | M each | Racing is the hardest on a C64 | All built (racing in 0.29.0); to be tried on a real C64 |
| CRT format | M | Needs a bank layout and tests on a cartridge | |
| Offline switch for the whole app | S to M | Must be tested for each feature that uses the internet | |
| Hosted service with accounts | L | Security, privacy, running costs | A decision by the owner |
| Marketplace with payments | L | Tax, refunds, payouts, illegal uploads | Hosted service, payment provider, legal advice |
| Collector editions | M | Money before sales | Producers, a game people want |

## What the audit changed in the plan

- **No outside assembler.** RetroPilot already had one that runs inside the app. Source from a person or a model never becomes a
  command on the computer. The program was byte for byte the same as the one from 64tass.
- **No second studio.** Byte School stays the place to write code by hand. A game can be copied there.
- **No database change.** Games are folders, like the projects of Byte School.
- **The hosted parts are a different product.** Accounts, payments and separated customers don't fit into a program for one
  household. They need their own service that uses the same engine code.
