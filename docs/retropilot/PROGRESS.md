# Progress

Read this first in a new session. It says what exists, what was checked and what comes next.

## State (2026-12-28): Phase 1 and the first engine

Built: design from a sentence, the first C64 engine (space shooter), build to PRG and D64, three kinds of tests, start on a C64 with
a check of its memory, playtest records, nine release gates, release package with a store draft, AI cost limit, agents with a stop
switch, and the page `/game-studio`. It is behind the setting `GAME_STUDIO_ENABLED`, which is off.

| Milestone criterion | State | Evidence |
|---|---|---|
| Sentence to structured design | Done | `test_gamestudio`: sentence, wishes, limits |
| Reusable engine chosen from a registry | Done | `engines/`, two engines |
| Original source made and changed | Done | `engine.asm` is new code; designs change by words or fields |
| Playable PRG | Done | 10 levels and 3 bosses were played to the end in the rules test (with extra ships) |
| Runs in an emulator | Done | VICE x64sc, PAL and NTSC: start, joystick, fire, pause, hits, speed |
| Evidence is kept | Done | Reports and pictures in the project folder |
| Transfer to a C64 | Built, **not proven** | Works against the simulated C64; no real C64 was reachable |
| Human playtest | Built, **not done** | A person has to play it |
| Release package | Done | ZIP with checksums; a draft until all gates are green |
| itch.io listing | Draft text made | Nothing was uploaded |
| Costs recorded | Done | Per game, with a limit |

## Second engine (2026-12-28): lane games

The owner wanted a lane game about customer relations next, made by the Game Studio itself, before the space shooter was tried on a real C64.
Built: engine `service-lanes` 1.0.0, designs from a sentence or a long description, a level editor for it, the same three tests, cover,
manual and package. The plan for the whole game is in [crm-the-game.md](crm-the-game.md); its first stage is the engine's example.

- An idea that fits no engine is refused with a reason. Before, it became a space shooter without a word.
- Parts used by both engines moved to `engines/common`. Space shooters still get the same bytes (a test holds the checksum).
- Checked: rules on PAL and NTSC; VICE x64sc on PAL and NTSC; same bytes from 64tass; the way from the pasted plan to a build in a browser.
- A test player that reacts after 0.4 seconds wins the normal game in about four minutes with 5 to 7 mistakes; one that needs 0.6 seconds
  gets to level 2. That is a stand-in, not a person.
- **Open:** a person has to play it. Nobody has heard its sounds. Nothing was tried on a real C64.
- Pitfall: the test player had no mistakes, so it did not show that one mistake took all lives. The tests now make each mistake on purpose.

## Brand and power-ups (2026-12-28)

The owner played "CRM: THE GAME" and asked for their brand in it. Built in engine `service-lanes` 1.1.0, for every lane game:

- **Your logo:** a picture from a file becomes a page before the title (`gamestudio/picture.py`: one color for each 8 x 8 dots, at most 192
  different characters). It is a text inside the design, so versions and copies keep it. Only a person can set it; AI models never get it.
- **Power-ups:** five with fixed effects and names of your own, a page that explains them, and a switch. A long description with a part
  about power-ups gives its names to the effects that fit.
- Checked: each effect by a test; the rules test on PAL and NTSC; VICE on PAL and NTSC; an upload in a browser.
- **Open:** what the owner thought of difficulty and fun; the web address (see [crm-the-game.md](crm-the-game.md)); nobody heard the new sounds.

## Hazards, boss and eight levels (2026-12-28)

Engine `service-lanes` 1.2.0. The owner asked for all of the suggested additions; this is the first part.

- **Hazards:** four with fixed effects and names of your own, announced first, chosen for each level. **Boss:** in the last level, or where you want it.
  Both can be read from a long description, changed with a sentence, in the fields and in the level editor.
- **CRM: THE GAME** has all eight levels of its plan now, with The Broken CRM at the end. A button on the page opens it ready to play.
- **Bonus rounds:** two kinds, with names of your own, after the levels you choose. **Backdrops:** nine, one for each level.
- An extra life comes every 100,000 points, not 50,000: simulated players with slow reactions had up to nine lives in the longer game.
- Checked: each effect by a test, all levels to the end by the test player, simulated slow players, VICE on PAL and NTSC (first level).
- **Open:** a person has to play it.

## Third engine (2026-12-28): platform games

- `engines/platformer` 1.0.0: up to 12 levels of up to 5 screens, 5 looks, 4 kinds of enemies, keys and a door, coins, springs, spikes, a time
  limit, high score on disk. How it works is in [its README](../../backend/app/gamestudio/engines/platformer/README.md).
- `model.py` moves the player exactly as the program does (compared step by step in the tests). With it the studio makes levels by lot and
  knows that each can be finished, plays them as the test player, and refuses to build a level drawn by a person that can't be finished.
- The page has an editor where screens are drawn block by block, with mouse, finger or keyboard.
- The example "CAVERN KEYS" has six levels drawn by hand. The test player finishes it on PAL and NTSC without losing a life. The name is
  provisional: nobody looked for trademarks.
- In VICE a test player now may ask Python for its way (`"pilot": "plan"` in `emulator_steps`). The example passed on PAL and NTSC, and
  made levels in all five looks passed too.
- Not verified: a real C64, how it sounds, and whether a person finds it fun or fair.

## Ladders and moving platforms (2026-12-28)

Platformer engine 1.1.0: ladders, platforms that move sideways, and lifts. They are in the level editor, in levels made by lot, and in the
words the studio understands ("add ladders", "add moving platforms to level 2"). "CAVERN KEYS" has a new third level, "LADDERS AND LIFTS".

- A design from before keeps its levels: both are off unless the design names them, and a test holds the checksum of old levels.
- Checked: program and model compared step by step on ladders, platforms and lifts; the example won on PAL and NTSC, and generated games
  won by the test player without losing a life; VICE on PAL and NTSC, also starting at the new level; editor, "Try level" and
  "Play in the browser" with the keyboard in Chromium.
- In VICE the test player lost one life in the new level. It plans exact steps and VICE answers a little late; the rules test loses none.
- **Open:** a person has to play it: is climbing fast enough, are the platforms fair? Never tried on a real C64.
- Pitfall: with moving platforms a search over time never ends, because every moment looks new. `way` compares where the platforms are
  instead. Before that the studio called a lift level impossible that is not.
- Pitfall: labels and constants in the assembler are the same name whatever their case (`ladder` and `LADDER`).

## A boss in platform games (2026-12-28)

Platformer engine 1.2.0: one boss in the last screen of a level, in the editor, in words ("add a boss", "the boss in level 3 needs 5 hits")
and at the end of a game made by lot. The test player beat it on PAL and NTSC with 1, 3 and 6 hits, and program and model agree in every step.
It was beaten in VICE on PAL and NTSC too. **Open:** a person has to play it. Scrolling, asked for at the same time, waits until Adventure Studio is done.

## Super CRM Brothers and templates (2026-12-28)

- The game is one HTML file with its data, rules and pictures apart (`frontend/public/games/FORMAT.md`). It is not a C64 program.
- Checked by scripts: a way through every level with gaps of at most 4 and climbs of at most 3, no place to get stuck, both secrets of each
  level, never more than 8 moving things (`frontend/tests/webGame.test.ts`); title to ending with each hero in Chromium at 60 steps and 60
  pictures a second; keys, touch, gamepad (simulated), forbidden storage, game over and continue.
- **Open:** a person has to play it (feel, difficulty, sound by ear), other browsers, a real phone and pad, a check of the name.
- Templates take names, texts and logos out and keep rules, levels, pictures and music. The first maker's pictures of the heroes stay.


### Characters, ferry and the web (2026-12-29)

- The owner asked for it: Daria is blonde with light skin and slim, Michal is the tallest and slimmest, JP is unchanged. The rules are the same for
  all three, so the levels stay fair.
- The game begins with a trip on the Staten Island ferry (can be skipped), and the harbor level shows the hall and the moving ferry. Original drawings.
- Looks and ferry are data now. Game Studio has a painter for heroes, a card for the ferry, and "Edit the original" next to the start without brands.
- "Put it on the web": a zip, an embed code and steps for WordPress and other hosts. Tested up to the finished zip; not on a real website.
- **Publish on Vercel and itch.io** (`services/web_publish.py`): the owner enters a key once, sees what goes where, and confirms each time. Needs
  the console's own computer or the console password. A Vercel project that was not made here is never touched. itch.io's page has to be made
  there by hand first. Tested with stand-ins for both; **no real upload was made**, and the download of itch.io's tool was never tried.
- **Decided order:** scrolling for the C64 platform engine, then Super CRM Brothers as a C64 game that can be cloned and edited, comes before
  phases 6 to 8 of Adventure Studio.

## Not verified

- Anything on a real C64, C64 Ultimate or TeensyROM.
- The sound: nobody has listened to it. That the SID registers are written is not the same.
- Whether it is fun, and whether the difficulty is right. The simple test player loses at level 3 without help.
- The Windows build with the new files (`packaging/windows/retropilot.spec` was changed, not run).
- Tapes, cartridges and old emulator saves with the free C64 ROMs in Browser Play.
- Design by a real AI model. The path was tested with stand-ins.

## Tried by a person

- 2026-12-28: the owner opened the example game (Star Patrol) on a phone, on a private test page with the same emulator core, the free
  ROMs and touch controls. "All good" was the answer to the questions about sound, difficulty and controls, with one remark: the ship
  did not go down. It does, but it started 18 dots above the lowest place. Engine 1.1.0 starts it higher. No playtest was saved in the
  app, so no release gate is met by this.

## Decisions of the owner (2026-12-28)

- Original C64 ROMs in Browser Play are replaced by free ones: done, see [browser-play-roms.md](browser-play-roms.md).
- These plans may stay in the public repository.

## Next steps, in this order

1. A person plays the example game in the browser and on a real C64, and saves a playtest for each.
2. Fix what they find. Then check a title for trademarks and approve a release.
3. Done on 2026-12-28 (engine 1.1.0): high score on disk. In VICE with the original KERNAL and 1541 ROM it was saved in 2.2 seconds and
   was there after a reset; another disk was not touched. On a disk that refuses writing (error 73) the game went on.
   To try: a real drive and the drive of an Ultimate. The app's library mounts disks read-only, so scores are not saved from there.
4. Done on 2026-12-28 (engine 1.2.0): level and wave editor on the Game Studio page, see the engine's README. A design without `plan`
   gets its levels from the numbers as before. Sentences about single levels ("level 3 should be all
   hunters from both sides") work by rule (`level_wish` in `spec.py`) and with AI (`set_levels` in its answer, checked like the rest).
   Engine 1.3.0: "Try level" plays one level in the browser, also before it is saved. It makes `try.prg`, not a build.
5. Lane games: play "CRM: THE GAME" and decide from that what stage 2 gets first.
   Done on 2026-12-28: hazards, boss, bonus rounds and a background for each level. For all games: a picture and color editor, a
   tune picker, and a button that copies a game. The copy gets a number in its title, because a game finds its high scores by title.
6. Platform games: done on 2026-12-28, see above. Next a person plays "CAVERN KEYS". What they say decides what comes first:
   scrolling, a boss, or the puzzle engine (all built since; see [implementation-roadmap.md](implementation-roadmap.md)). Ladders and moving
   platforms are built, see above.

7. Scrolling in the C64 platform engine, then Super CRM Brothers as a C64 game; after that Adventure Studio, phases 6 to 8
   (see [adventure-studio.md](adventure-studio.md)).
8. Asked for on 2026-12-29: more file formats, copying to the C64 Ultimate, cover art, publishing on itch.io. See "Getting a finished game
   out" in [implementation-roadmap.md](implementation-roadmap.md).

## How to go on

```bash
cd backend && pytest -q tests/test_gamestudio.py     # 64tass on the PATH adds a comparison with another assembler
cd frontend && npm run build                         # also copies the emulator core the VICE tests need
```

The engine is explained in `backend/app/gamestudio/engines/space_shooter/README.md`. After a change to `engine.asm`, run the VICE
tests on the page too: the rules test does not know about the screen, sprites over text or sound.

## Pitfalls met

- Browser Play guesses from the screen whether arrows type or steer. It took the blocks of a platform game for a text adventure (0.13.0), so
  games of the Game Studio now say themselves that they are played with the joystick (`joystickOnly`). "Try level" never guesses: a test
  there says nothing about "Play in the browser".
- The free Open ROMs KERNAL reads files but hangs when it writes one to a 1541 (VICE). The engine knows it and only reads.
- Labels are not case-sensitive in the assembler: `LIVES` and `lives` are the same name.
- `$0340-$0357` belongs to the game's report. Other tables there made the game stop in VICE while the rules test passed.
- A test step in `emulator.py` may not have the same `id` as the `do` of another step.

## Super CRM Brothers for the C64 (platformer engine 1.3.0 and 1.4.0)

- New in the engine, for every platform game: levels that scroll (up to 8 screens), the looks New York and Harbor with a skyline, signs
  behind a level, and up to three heroes to choose from on the title. All can be edited in Game Studio.
- "SUPER CRM BROTHERS" is a finished example in Game Studio: 5 levels, JP, Michal and Daria, the Staten Island Ferry, a boss. It is a game of
  its own, not a copy of the browser version: no weapons, no special powers, no story pages.
- All pictures and levels were drawn for RetroPilot (`skylines.txt`, `tiles.txt`, `example-super-crm-brothers.json`).
- Checked: the test player wins it on PAL (Michal) and NTSC (Daria) without losing a life, and it runs in the emulator on both. Games without
  scrolling come out byte for byte as before.
- Not checked: a real C64, and whether people find it fun.

## Super CRM Brothers: eleven players and a product in each level (0.19.0)

- Players: JP, Michal, Daria, Gwen, Princess, Nandini, Agustin, Hesham, Fernando, Julien, Liam, in the browser and on the C64. In the browser
  each has another mix of weapon, special and speed. The one to be freed is now a customer, since Princess plays.
- Each level teaches one product: a card after the level, in the browser also a question. The right answer opens the next level, a wrong one
  shows the card again. New browser level 1-4, The Five-Star Store. The boss is now in 1-5.
- Browser: the two secrets of a level give two more cards. The product book in the menu has 15 pages and keeps what was found.
- All of it can be edited: heroes added and removed (up to 12), lesson, question and cards in each level; on the C64 the lesson of each level.
- Texts say nothing about prices. What is not on sale yet is marked "in development" on its card; internal systems are left out.
- Assembler: the largest program is now 38 KB instead of 32 KB, up to the BASIC ROM.
- Not tried: a real C64, and a person playing it.

## More file formats, and copying a build to the C64 (0.21.0)

- `gamestudio/formats.py` makes D71, D81, T64, TAP and CRT from the tested program when somebody asks. Nothing is stored in the project, so
  old builds have them too, and PRG and D64 stay byte for byte as they were.
- CRT: type "Magic Desk", 8 KB banks. 60 lines of our own code copy the game into RAM and switch the cartridge off. Limit: a program up to
  $D000. TAP: the pulses of the KERNAL's own SAVE, so it loads slowly (4 to 10 minutes for the examples). High scores are kept on disks only.
- "Copy to my C64" on the build uses the copy jobs of the Files page: approved folders only, read back and compared, never replaces a file.
  It can start the copy from there afterwards. A disk started by the app is write-protected, as for every game on the stick.
- Checked in VICE 3.7 (x64sc, true drive, original ROMs of the tester, not part of the project): all six examples as CRT (two of them also
  NTSC), T64 of three, D71 of four, D81 of three, TAP of Star Patrol. The program in memory was compared with the PRG. CRT, T64, D71 and D81
  were also played for a moment; the TAP was only seen on its title. `c1541 -validate` accepts the disks, and the game's own routine
  wrote a new high score to D64, D71 and D81.
- Not checked: a real C64 Ultimate, real drives, a real tape, a cartridge made of it; TAP of the other games.

## Covers to choose from (0.27.0)

- `gamestudio/covers.py` makes covers from what is in the game: levels, rooms, bosses and enemies, and pictures from the VICE tests of the same
  design. Each engine lists its pictures in `studio.scenes()`. Words of the description decide which comes first. Four layouts, up to
  eight suggestions, one line of own text, or the maker's own picture. No AI and no upload.
- Sizes: 630 x 500 for itch.io, 600 x 800 for the library, 1800 x 2400 at 300 dpi for a printed box. All drawn in whole dots.
- The choice is kept in `project.json`, the own picture as `cover-own.png` in the project's folder, with everything else in the file removed.
  The package gets `cover.png`, `cover-tall.png` and `cover-box.png`, and the origin in `PROVENANCE.json` and `LICENSES.md`. Without a choice a
  package gets the same automatic cover as before; for a space shooter it now shows only bosses and enemies the game really has.
- The game in the library gets the cover too, unless a person set a screenshot there.
- If the design changes and the picture is gone, the page says so and asks for another choice.
- Not checked: a printed box, and a real page on itch.io.

## Puzzle Studio (0.28.0)

- New engine `c64-puzzle` and example game "THE QUIET DEPOT": twelve boards with ice, crates and plates, holes, cracked floor, gates, arrows and
  gems. No lives and no clock; fire takes moves back. The title chooses the board to begin with. Up to three stars for a board.
- The studio solves every board before it builds a game, and tells which one can't be finished. Boards come by lot, by words ("make board 3
  harder") or from the new board editor, which solves the board while it is drawn and can show the way out.
- The rules exist in 6502 code, in Python and in TypeScript. Tests compare all three on 40 random boards with 40 to 60 moves each, and
  taking every move back; the checks of each build compare the whole board in the C64's memory after every move.
- Example, quick check: 12 boards solved on PAL, the first 5 on NTSC, at most 35 to 47 % of the time of a picture. VICE (EmulatorJS core) PAL
  and NTSC: two boards each, 20 moves compared.
- Found on the way: a wide room with many gems has too many orders to find the shortest way. A second search now finds a good one, and the game
  calls it the goal.
- The checks of a run in VICE now also want points or solved boards when a kind of game has its own test player.
- AI Studio is called Byte School now. Its address stays `/studio`.
- Not checked: a real C64, the sound by ear, a person who judges how hard the boards are.

## Racing Studio (0.29.0)

- New engine `c64-racing` and example game "FIVE ROADS HOME": five tracks seen from above, three laps against five rivals, with oil, slippery
  road, boosts, water, trees and islands in five landscapes. The whole picture scrolls dot by dot. The title chooses the track to begin with.
- The studio drives every track before it builds a game, and tells which one has a gap in the road or rivals nobody can beat. Tracks come by lot, by
  words ("make track 2 longer") or from the new track editor, which races on the track while it is drawn and can show that race.
- The rules exist in 6502 code, in Python and in TypeScript. Tests compare all three on twelve tracks, half of them with everything next to
  everything, 400 steps each. The checks of each build compare every car after every step.
- Example, quick check: all five tracks finished first on PAL, one on NTSC; 12,648 of 17,056 and 12,561 of 14,495 cycles. VICE (EmulatorJS
  core) PAL and NTSC: one race each, with every compared stretch equal in every number. The largest game (1,200 rows) was raced in VICE on PAL.
- Found on the way: the comparison in VICE guessed when a joystick push arrived, and was wrong most of the time. The game now notes the
  joystick of its last 64 steps, so nothing is guessed. And the quick check did not notice rivals of another speed; now it does.
- The assembler lets this engine use the memory behind the BASIC ROM; for all others the limit is as before.
- Not checked: a real C64, the sound by ear, a person who judges how hard the races are.

## Offline mode (0.30.0)

- One switch, Settings, Internet (`OFFLINE_MODE`), keeps the whole app off the internet. The home network goes on: the C64, phones, the smart
  plug, another RetroPilot at home, an AI program on this computer. Below it stands a list of everything that uses a network, and what it does now.
- `app/net.py` has the gates: every `httpx` request with each step of a redirect, `socket.getaddrinfo` (an outside name is refused before it is
  looked up), `open_connection`, and a check before git, the updater, butler and ffmpeg start. A home name that points outside is refused too.
- Switching on also stops the background job at work, a live stream to outside and open calls to boards. A stopped job writes no result. Jobs that
  need no internet (backup, saves folder, copying to the C64, library sync at home) go on.
- In the browser, each page gets a Content-Security-Policy that allows only its own server: pictures, videos and scripts from outside stay out.
- Any device at home may switch it on. Switching it off needs this computer or the console password.
- Tests: `tests/test_offline.py`. One of them reads the source and fails when a file starts using the network without being on the list.
- Found on the way: the emulator in the browser (EmulatorJS) asks its maker's site for a newer version at every start; it is on the list and
  stops too. Ollama's cloud models counted as "on this computer"; now they count as the internet, also for the Game Studio's own permission.
- Clicked through in a browser with the switch on: 14 pages, Super CRM Brothers, and a racing game in the emulator, no request to outside.
- Limits: a link a person clicks opens in the browser; a local AI program may go online by itself; a request already under way may still end; a
  proxy in the environment is used for home addresses as before.
- Not checked: Windows, and the network traffic measured from outside the app.

## Legacy interface (0.31.0)

- Settings, Look, Interface: "New: 8-bit" or "Legacy: the old version". Also behind the Look button on every page and in Search (Ctrl+K). It is
  kept on the device, like the rest of the look, and what was chosen for the new look comes back with it.
- `src/classic.css` is the stylesheet of 0.21.0 as it was, and after it what newer parts need. `src/services/surface.ts` puts it on the page in
  place of `eightbit.css` and `fonts.css`; it is loaded only by those who chose it.
- The menu has its groups open with the old signs, Home has the old order with Machine, Now playing and Drives in view. There is no landscape,
  pet, opening film or screen saver, because there was none. The settings for those are hidden while Legacy is on.
- Differences from 0.21 that stay: pages made or changed since then keep their newer contents (Library filters, Settings in sections, Arcade,
  Handbook), the update button stays at the top, and a few words are the newer ones.
- Compared with a build of 0.21.0 side by side: Home, Settings and Game Studio, on a large screen and a phone. Clicked through in Chromium in the
  old look: 33 pages, no script error, nothing wider than a phone's screen.
- Found on the way: a long folder name on Tidy my games was wider than a phone, in the new look too. Now it breaks.
- Not checked: other browsers, Windows.

## Endless play, a demonstration and five more customers (0.32.0)

Stage 3 of [CRM: THE GAME](crm-the-game.md), in engine `service-lanes` 1.3.0, so every lane game can have it.

- **Endless play** (`endless`, off in older designs): the win stays a win. On its page fire goes on with level 1, with the same points and
  lives, and everybody is an eighth faster in each round, up to the sixth. Levels are numbered on, up to 99; the score stays at 999,999.
- **Demonstration** (`demo`, on): between the title pages the C64 plays for half a minute, the first four levels in turn. The player is part of
  the program. Fire starts a real game at once; no high score is kept. Older games get it when they are built again.
- **Five more kinds of people** (`more_guests`, `extra_names`, or in the levels): prospect, loyal, ghost, creeper, dodger. Those that come in a
  game have a page of their own before it, and stand in its manual and in the picture editor.
- Words: "endless play", "more kinds of customers", "without a demo"; and names from a long description.
- The new code is in `more.asm`, behind the pictures, since the room below `$2000` is almost used up.
- Checked: rules on PAL and NTSC, each new kind by itself, mistakes, the score at its end, three title rounds; the same bytes from 64tass; VICE
  x64sc on PAL and NTSC with pictures. The busiest picture on NTSC ends 27 lines before the next one.
- **Open:** a person has to say whether the new customers are fun and whether round two is too fast. Nothing was tried on a real C64.

## C64 games as a web page (0.32.0)

Stage 4 of [CRM: THE GAME](crm-the-game.md), for every C64 game the studio builds.

- **One page, one file** (`gamestudio/web.py`, `webplayer.html`): the finished program and a small player of our own, about 45 to 75 KB. No ROM, no
  emulator core, nothing loaded from or sent to anywhere. Under a build: "Phone and web page", with a QR code for the home network.
- The player knows what the studio's engines use: the 6510, the VIC-II with line interrupts and sprites, three voices of the SID without its
  filter, and the KERNAL calls for the high score. **It is not a C64 emulator**: other programs do not run in it. An engine that uses more of
  the machine has to be tried in it. It always runs as PAL.
- Touch joystick and fire (both at once), keys, gamepad, pause, sound, full screen. High scores stay in the player's browser. "Score picture"
  makes a PNG on the device; it goes only where the player sends it.
- "Put it on the web" is the same as for Super CRM Brothers. Its Publish buttons open for a C64 build only after the release approval; the
  download works before. The zip now has a manifest, an icon and a service worker, so a site with https can offer to install the game and it
  plays without internet. That goes for both kinds of games. A game published on Vercel is still the page alone.
- Checked: all eight examples start and play. For the six engines the same joystick for 1,322 pictures gives the same states, lives and
  scores as the machine of the quick check (`test_gamestudio_web.py`). Title and first level of four games compared by eye with VICE x64sc PAL: the same
  picture, slightly other colors. 1 to 2 ms for a picture on the computer used. In Chromium as an iPhone 13, upright and on its side: two
  fingers, score picture, pause, high score kept; the installed copy started with its server switched off.
- **Open:** no real phone, no Safari, and nobody has heard its sound. The page of RetroPilot itself has no https at home, so installing works only
  from a website.

## Two bonus rounds with rules of their own (0.32.0)

- **Find the odd one out** (`find`): four stand there, three of a kind and one other. Hit the other one; ten turns, 1,000 points for each, a
  little less time every turn. **Remember the order** (`order`): two to six counters light up; go to them in the same order and press fire.
- In CRM: THE GAME they are "Duplicate Data Cleanup" and "Server Rescue". In the level editor, from the words of a long description, and in the
  manual, which now explains the bonus rounds. New games made from a sentence still begin with the two older kinds.
- Checked: VICE x64sc with pictures (find on PAL, order on NTSC); the test player gets all points in each round; a wrong hit or counter ends only that turn; doing nothing costs nothing.
- **Open:** whether the order is too hard to remember, or the time too short, has to be said by a person.

## Four more hazards (0.32.0)

- `lure`, `creep`, `hold`, `return`: one is taken away, all want one thing more, nothing comes back for a moment, who leaves comes in again. In
  CRM: THE GAME they are Competitor, Scope Creep, API Failure and Churn Zombie. Of the first four only
  `hurry` changed: who is served then brings half the cash. Points stay.
- The four come only when a level names them or `more_hazards` is on. Up to four of the eight in one level. In the
  level editor, the settings, wishes ("add more hazards", "rename hazard 8 to ..."), long descriptions and the manual.
- Checked: a test of each effect; VICE x64sc with pictures (lure and hold on PAL, creep and return on NTSC); one whole level each by the test
  player: 0 to 2 lives lost, 3 with the older "two more people".
- **Open:** whether they are fun and fair has to be said by a person.

## Two players take turns (0.32.0)

- Lane games: left or right on the title page chooses two players. One joystick, handed over after a lost life and after each level. Each has
  a level, lives, points, cash and satisfaction of his own and a color; the page after a game shows both scores and who won.
- A setting ("Two players can take turns"), on also in older lane games when they are built again. Who does not touch it plays alone as before.
- Playing at the same time is not possible; a description that asks for it is told so.
- **Open:** whether handing over after each level feels right has to be said by people.

## Two players in platform games (0.33.0)

- Up or down on the title page chooses two players; where there are heroes to choose from, each picks one. They change after a lost life and after
  each level. The whole level is kept for the one who waits: coins, keys, beaten enemies, the hits of the boss, the time and the place.
- On in SUPER CRM BROTHERS and CAVERN KEYS and in new games from a sentence; a setting for all others. Off in designs that already exist, and those
  give the same bytes as before.
- **Open:** played by the test player and in VICE only, not by people.

## Previews, OMER and two names for two games (0.34.0)

- **Previews of every kind of game** on the Game Studio page: a still picture on each card; a click opens a panel with a demo of 8 to 10 seconds, a
  screenshot, what the player does, features and "Create this type of game". No video: `scripts/make_previews.py` lets the test player play a finished
  example in the player of `webplayer.html` and keeps one moment of that machine and the joystick from there on (about 70 KB for each demo). The page
  goes on from that moment and plays it again. A demo loads when it is opened and stops when it is closed; the picture stays with reduced motion or after an error.
- **After a change** of an engine, an example or `webplayer.html`: run that script again. `test_previews.py` and `previews.test.ts` fail when the
  player differs or a kind of game has no preview.
- **Two games had one name.** The browser game stays Super CRM Brothers. The C64 example is now CRM QUEST: PIPELINE RUN; its id, file and
  design are otherwise the same. Copies that people already opened keep the old title and their scores. Platform games can have titles of 24 letters.
- **MICHAL** has no hat any more in the browser game. **OMER** is the twelfth hero in both games. The browser game's list of heroes can grow to
  24; the choosing page shows twelve at a time. The C64 engine stays at twelve.
- Checked: all twelve heroes finish the first level of the browser game in its rules, MICHAL and OMER also on the page from title to result; each preview
  in Chromium on a desktop and a phone size.
- **Open:** no person has looked at the previews on a real phone or in Safari.

## Two players in space shooters and races (0.35.0)

- **Space shooters** (engine 1.4.0): left or right on the title page chooses two players. They change after a lost ship and after each level. A level
  goes on with the enemies that were left, and a boss keeps the hits he took.
- **Races** (engine 1.1.0): up or down on the title page. They change after each race; the second car has a color no other car has.
- Everybody has a level or track, ships or tries, and points of their own. The page after a game shows both scores, who goes on and who won.
- On in STAR PATROL, FIVE ROADS HOME and in new games from a sentence; a setting for all others. Off in designs that already exist.
- With this, every engine where taking turns makes sense has it. Adventures and puzzles stay for one.
- **Open:** played by test players and seen in VICE only, not by people.

## Something to throw in platform games (0.36.0)

- Engine 1.7.0, `throw.asm`: the joystick pulled down throws one thing straight ahead; at a ladder, down climbs as before. Fire and up still jump, so the
  check that a level can be finished did not have to change, and no level needs a throw.
- It beats every enemy for 100 points (a jump gives 200), also the spiky one that nobody can jump on, and is a hit for the boss.
- A setting ("The player can throw things"), on in CAVERN KEYS and in new games whose sentence asks for a weapon, shooting or throwing. CRM Quest:
  Pipeline Run stays as it was. A game without it is the same, byte for byte, as in 0.35.0.
- The picture of what is thrown can be drawn again and colored in the picture editor.
- **Open:** seen in VICE (PAL) and in the test machine (PAL and NTSC); not played by people, sound not heard.

## Super CRM Brothers: the way to the C64 (0.37.0)

- The owner looked for a way to play the browser game on a C64 Ultimate and found none, although CRM Quest: Pipeline Run exists. Now the title page of the
  browser game has a button "Play on your C64 Ultimate" (only inside RetroPilot, not in copies on the web, never during play), and there are links in the
  Arcade, on the start page, in the Game Studio and in the search.
- The page `/play-on-c64/super-crm-brothers` builds the example once, starts it on the connected C64, or gives the files for a USB stick. It says what
  the C64 game does not have. No new API: it uses the example, build, start and copy that were there.
- Platformer engine 1.8.0, `quiz.asm`: a level can end with a question about its lesson. Up and down choose, fire answers; right at the first try gives
  1,000 points, a wrong answer can be tried again, and without one the game goes on after about 20 seconds. CRM Quest: Pipeline Run asks one after each
  of its five levels. The level editor of the Game Studio changes, adds and removes them. This runs on every C64.
- A platform game may now go on behind the BASIC ROM (up to $BFFF, as racing games do): twelve levels with twelve questions and twelve heroes did not
  fit before. Seen in VICE with the last question behind the ROM. The test player answers the questions too.
- `secret.asm`: a hidden door (`D`) in a level that scrolls leads to a secret room with coins and a card. CRM Quest has two in each of its five levels,
  with the ten cards of the browser game. The studio refuses a door that can't be reached. Doors are drawn in the level editor like any block.
- All this fits into ordinary memory, with about 13 KB left in CRM Quest. The extra memory of the Ultimate is meant for what does not fit: large
  pictures between the levels, for example.
- **Open:** tried with the simulated C64 only. A larger version for the C64 Ultimate alone, with its extra memory, is asked for and not built.

## 0.38.0 (2027-01-01): large pictures after the levels

- Platformer engine 1.9.0, `page.asm` and `pack.py`: a level can end with a picture of up to 304 by 144 dots. All five of CRM Quest: Pipeline
  Run together take about 4 KB. They run on every C64 and need neither a disk nor extra memory, so they also come along with a start over the network.
- Level editor: an image file becomes the picture of a level and is shown as the C64 shows it (`POST /api/gamestudio/level-picture`, stores
  nothing). Never sent to a model; not in a template; named in the list of origins.
- Special moves (`moves.asm`): down and fire. Slow time, discovery or helpers, one for each hero, the same as in the browser game. Chosen in
  Game Studio under "All fields". At most 6,700 of 19,656 cycles in a step while one is used; seen in VICE, PAL and NTSC.
- `scripts/make_postcards.py` draws the five pictures; original.
- Checked: simulator (every character, color and shape; the tiles are the same bytes afterwards), VICE PAL and NTSC, turning pages and scrolling.
- Extra memory (REU), tried in VICE with a small program that is not part of the app: found and measured right with none, 512 KB and 16 MB. Not
  used by a game yet, and not tried on a real C64 Ultimate.
- Not checked: a real C64 or C64 Ultimate; people playing.

## 0.39.0 (2027-01-01): larger levels for CRM Quest: Pipeline Run

- The five levels have 7 or 8 screens instead of 4 or 5: 39 in all, 17 of them new. 40,296 of 47,103 bytes. Each level gives 250 seconds.
- **Fixed:** about 20 coins were too high to jump to, so the bonus for all coins could not be had in any level. The studio's check only looks at
  keys, hidden doors and the exit. `test_gamestudio_platformer_reach.py` now checks every coin, key, heart and hidden door of this game.
- **Fixed in the engine (1.9.1):** with so many enemies in a level, 24 of 10,712 pictures took longer than an NTSC machine has. Enemies two screens
  away are left out when places on the screen are worked out, and after scrolling only the sprites move along. Now none, and 11 lines to spare. How
  anything moves is unchanged.
- Checked: the test player finished each level with enemies and without losing a life; every new screen seen in VICE (PAL).
- Not checked: a real C64 or C64 Ultimate; people playing, so how hard the levels are is a guess.

### 3D Studio: first-person shooters in a maze (0.39.0)

- New engine `c64-maze-shooter` and example game "NIGHT CIRCUIT": five mazes seen through the player's own eyes, with three kinds of machines that
  shoot or chase, red and blue keys, locked doors, crystals, health, charges, a map in the pause, five sets of colors, music and a saved high score.
  All of it is original; a text that names a known game gets a remark that nothing of that game is used.
- The studio solves every maze before it builds a game and names what nobody can get to. Mazes come by lot, by words ("make maze 2 harder") or from
  the new editor, which solves the maze while it is drawn, shows the way out, and lets a person walk through it in 3D on the page.
- About 45,000 cycles a picture: around 20 pictures a second on PAL and NTSC. The clock counts pictures of the television, so a full room does not
  slow the game down. The checks of a build ask for at least ten.
- VICE (EmulatorJS core), PAL and NTSC: all ten checks each, the first maze walked through to its way out with the joystick alone. Quick check: all
  five mazes of the example, and 16 of 18 other mazes by lot finished at the first try; in the other two the test player lost a life.
- Found in VICE, not by the quick check: the map in the pause wrote into the game's variables (score, pause), and on NTSC the clock of the title
  never ran. Both have a test now.
- Limits: one height, one weapon, one player, at most 24 machines and things in a maze, and the nearest three are shown.
- Not checked: a real C64 or C64 Ultimate, the sound by ear, people playing (how hard the mazes are is a guess).

## 0.39.1 (2027-01-01): "Update now" says what it does

- The owner's button did nothing that could be seen. On a clean Windows machine the released one works (41 seconds from 0.38.0 to 0.39.0). Under the
  computer's network address it is refused, like on any other device, and only a short message said so; that is the likely reason, not a proven one.
- Now: an explanation with the address that works, the question as a part of the page, each step while it installs, and the reason when it fails, with the
  one command that always works. The script writes every failure to its log, tries again when files are in use, downloads without the slow progress
  bar, and ends only when the new version answers.
- `.github/workflows/windows-update.yml` installs 0.38.0 on a real Windows machine and presses the button, with the released updater and with this one.

## 0.40.0: the C64 Ultimate's speed for games of the 3D Studio

- Maze engine 1.1.0: where programs may choose the processor's speed (`$D031`, "U64 Turbo Registers"), a game takes the fastest and draws one picture for
  each of the television, 50 or 60 a second instead of about 20. It plays at the same pace, and saves the high score at the usual speed. Every other C64
  plays it as before. The title says FULL SPEED, and Game Studio and the manual say how to switch it on.
- The facts about the register come from notes of other projects on the web; sources differ on whether the fastest is 48 or 64 MHz. The engine needs
  neither number.
- Checked: the quick check with a faster processor (PAL, NTSC, high score on the disk), VICE without one (PAL, NTSC: all ten checks each).
- Not checked: a real C64 Ultimate. VICE has no such register.

### The Broken CRM makes its own problems (0.40.0)

- Lane engine 1.4.0: a boss can leave a problem behind when it goes to another lane. CRM: THE GAME uses it: duplicate records, corrupted data, unpaid
  invoices. Other games with a boss stay as they were; "add boss problems" or "All fields" switches it on, and a new game with a boss has it.
- Checked: each of the three, the last level won by the test player with four different lots on PAL and NTSC without needing more time for a picture,
  and VICE (the last level on PAL with pictures, the whole game on NTSC).
- Not checked: people playing. The level is meant to be harder now; whether it is too hard is a question for a playtest.

## 0.41.0: hidden doors in the 3D Studio

- Maze engine 1.2.0: letter `S`, a door that looks like the wall beside it, also on the map. Walking against it opens it: 500 points. One line before
  the maze says that there is one.
- The studio refuses a maze whose way out or key needs a hidden door, and the page says the same while drawing.
- New games have them, NIGHT CIRCUIT has them in four of its five mazes, other saved games stay as they were. "Add hidden doors" and "no hidden doors"
  change the mazes of a game.
- Checked: maze tests, page tests, VICE on PAL and NTSC (the first maze to its way out, with all ten checks each). Opening a hidden door was checked
  on the simulator, not by a person playing.

### A boss in the 3D Studio (0.41.0)

- Maze engine 1.3.0: letter `K`, a warden in another color that takes 4 to 20 shots and keeps the way out shut. At half of its strength it wakes
  everybody; stars in the last line show what it still takes; 2,000 points.
- "Add a boss", "add a boss called Big Bertha", "the boss takes 8 hits", "add a boss to maze 2", "no boss". Games saved before stay as they were.
- The studio and the page refuse two bosses in a maze, and a boss behind a hidden door.
- NIGHT CIRCUIT has one in its last maze. The test player beats it and gets out.
- Not checked: whether it is fun or too hard. That needs people.

### A time limit in puzzle games (0.41.0)

- Puzzle engine 1.1.0: the field `seconds` (0: no clock, else 3 to 20 for each move of the goal, and ten more for the board). The clock is at the top
  right, turns red and can be heard in the last ten seconds, and stands still in a pause. At 0:00 the board begins again; nothing else is lost.
- "With a time limit", "against the clock", "8 seconds per move", "more time", "no time limit". Games saved before have no clock.
- Checked: puzzle tests on PAL and NTSC (time up, pause, four boards won with 3 seconds for each move), and VICE on both.
- Not checked: whether the usual six seconds feel right. That needs people.

### A second weapon in the 3D Studio (0.41.0)

- Maze engine 1.4.0: letter `H`, a heavy blaster. Every hit counts twice, also on the boss; it is kept from maze to maze until a life is lost, and gives
  10 shots. In the hand it has two barrels and its own color. Both pictures are original and can be drawn again.
- New games have one in their middle maze, NIGHT CIRCUIT has one in DOCKING RING, other saved games stay as they were. "Add a second weapon", "add a heavy
  blaster to maze 2", "no second weapon".
- Checked: maze tests and page tests, VICE on PAL and NTSC (picked up, used, maze finished, ten checks each).
- Not checked: whether it makes the boss too easy. That needs people.

### Fuel in racing games (0.41.0)

- Racing engine 1.2.0: letter `f`, pumps on the road, and for each track `tank`, the rows a full tank lasts (0: no fuel is needed). Every row costs one.
  The gauge stands beside the speed; at a quarter the game says so. An empty tank makes the car as slow as beside the road, so it always gets on.
- "With fuel", "add fuel to track 2", "a bigger tank on track 2", "no fuel". The track editor draws pumps, sets the tank and says where the studio's
  driver runs dry. The line of the rivals leads over the pumps; the driver heads for one when the tank is less than three quarters full.
- FIVE ROADS HOME needs fuel on MIDNIGHT MILE. Games saved before stay as they were: without a tank nothing of it is in the program.
- Checked: racing tests and page tests, VICE on PAL and NTSC (ten checks each), the picture looked at.
- Not checked: whether the tank sizes feel right. That needs people.

### Two players in the 3D Studio (0.41.0)

- Maze engine 1.5.0: up or down on the title page chooses two players. One joystick, handed over after a lost life and after each maze. Each has a maze,
  lives, shots, the heavy blaster and points of their own. The name stands over the points while playing, and at the end both scores and who won.
- On in new games and in NIGHT CIRCUIT; games saved before get it with "add a two player mode" or under All fields. Who touches nothing plays alone.
- "PRESS FIRE" on the title page of these games now goes on and off as in all others; it stood still before.
- Checked: maze tests, page tests, VICE on PAL and NTSC (ten checks each), the pages for two looked at in VICE.
- Not checked: two people playing it.

### Teleporters in puzzle games (0.41.0)

- Puzzle engine 1.2.0: a board can have two teleporters (letter `@`). Who steps or slides onto one stands on the other and stops there. Crates can't go
  onto them. Taking a move back works across them.
- In the board editor, in boards made by lot (a wall without an opening between the two, and the way out needs them) and as words: "add teleporters",
  "without portals". The rules stand in the engine, in `model.py` and in `puzzlePlan.ts`; the same tests compare all three.
- New games use them with the other pieces. Saved games keep their own list of pieces and their boards.
- THE QUIET DEPOT has a thirteenth board, THE SHORT CUT.
- Not checked: people playing it.

### Shots in the Racing Studio (0.41.0)

- Racing engine 1.3.0: `shots` from 0 to 9 for each race. With shots the button fires and only up is gas. A rival that is hit spins and stands for 80
  steps. One shot flies at a time; nobody shoots while spinning or after a crash. Rivals don't shoot.
- New games have them when the sentence asks ("with weapons", "5 shots"); saved games get them with "add weapons" or under All fields. FIVE ROADS HOME
  has three for each race. A game without shots plays as before, with fire as gas.
- The studio's own driver never shoots, so every track can still be finished well enough without a hit.
- Not checked: people playing it, and how strong a hit should be.

### Steps to the side in the 3D Studio (0.41.0)

- Maze engine 1.6.0: the joystick down together with left or right steps to that side. Fire with left or right still turns, because that is how one aims.
- On in new games and in NIGHT CIRCUIT. Saved games keep walking back in a curve until somebody asks ("add sidesteps") or ticks the box.
- Not checked: people playing it.
- Fixed on the way: the quick check could call a sound 3D game broken ("wrote into the program itself") when the one byte the sounds keep among the
  code stood above `$2000`. That depended only on how large the game was. The game itself was fine.

### Enemies in puzzle games (after 0.41.0, not released)

- Puzzle engine 1.3.0: after each move of the player every enemy goes one cell over floor, or turns round. They stand in the way like a wall. When one
  gets the player, the game says so and takes that move back. At most six on a board.
- They are part of the board (`W` `w` `M` `m`), so the solver, taking back and the page's "Show me the way out" know them without anything more. The same
  rules stand in `engine.asm`, `model.py` and `puzzlePlan.ts`; random walks over 40 boards compare all three, 20 of them with enemies.
- Only in games that ask for them ("add enemies") or where somebody draws them. Example: the board THE NIGHT WATCH.
- Seen in VICE, PAL and NTSC: the board solved in its goal, 33 of 33 moves as the rules say; the message and the move taken back.
- Not checked: people playing it, real hardware.
