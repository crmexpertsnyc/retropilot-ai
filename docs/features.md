# Everything RetroPilot does besides making games

For the Game Studio see the [README](../README.md) and [docs/retropilot](retropilot/PROGRESS.md).

## Using it

* **Console** — connection, firmware, current game/disk, drives, joystick mode, AI model, recent actions,
  big PLAY / RESET / MENU / DISK / JOYSTICK / KEYBOARD / POWER buttons and the *Ask your C64…* bar (🎙 uses
  the browser’s speech recognition where available; press `/` to focus).
* **Catalog** — search the Assembly64 online catalog (Gamebase64, OneLoad64, CSDB, HVSC …) and play or
  add titles; “Play <title>” uses it automatically when a title isn't in your library
  (needs `ASSEMBLY64_CLIENT_ID`, see [docs/assembly64.md](assembly64.md)).
* **Library** — PC64 files (.p00) under their real C64 names; search, favorites, recently played, format/publisher/year/genre/players/port filters,
  cover art (URL per title, or a generated tile). Title pages have Play, Mount, disk selector, Favorite,
  metadata editing and the disk directory.
* **Release years** — finds when each game first came out (the earliest release in CSDb, through the online catalog). You see every
  year before anything changes. Every list of games can be sorted by year, oldest or newest first.
* **Get it on itch.io** — download a game on its itch.io page, and the app unpacks it and adds it to the library by itself (in a browser
  on the PC the app runs on).
* **On my C64** — the games on the Ultimate's own USB stick: play them from there or add them to the library.
* **Mouse** — firmware 1.2.1+: use your phone as a trackpad, or 🖱 on the live picture to use your own mouse on the C64.
* **Desktop** — C64 Screen → 🖥 Desktop: the C64 fills your screen and your mouse and keyboard work on it (GEOS, C64 OS, paint programs).
* **Controller** — joystick (true press/release, port 1/2, optional arrow keys + space), full C64 keyboard
  with latching SHIFT/C=/CTRL and hold‑to‑hold keys, text typing. **RELEASE ALL** is always in the top bar.
* **Menu** — the Ultimate's own menu over Telnet in a browser terminal (works on current C64U firmware);
  on firmware with `menu_screen` also a live 40×25 view with closed‑loop navigation.
* **Display** — the C64 at 50 fps with sound; Play buttons jump here and start picture + sound
  automatically. **TV mode** (double‑click / F), **screenshots** (📷 / S), **⏱ latency readout**,
  the Ultimate menu side panel, and **Go live** (Twitch/YouTube RTMP) / **⏺ Record** (MP4).
* **Library sync** — two copies of RetroPilot at home (say, the Windows app and the browser version) share games, favorites and
  ratings, both ways, without an account. Nothing is deleted, and nothing leaves your network. Both can show the same C64's
  screen and play its sound at the same time.
* **Amiga games** — disk images (.adf, and zips with several disks) play in the browser, in an emulator you add with one button. It starts
  with the free AROS ROM; your own Kickstart file works too and never leaves your computer. Play → Amiga games lists games to add, buy or
  look at, and every title says whether it is yours, free to have, for sale or a link only.
* **Where a game can run** — the play buttons say which places can start a game now, and why not ([play-targets.md](play-targets.md)).
* **Look** — a hard 8-bit surface: pixel frames, an icon and a colour for every part of the menu, and moving pixel landscapes at the top
  of the pages. Settings → Look has eight themes for one click, light and dark, seven colours, monitor lines, a still landscape or none,
  seven fonts, a pet in the menu, button sounds and a screen saver. The **Look** button at the top of every page has the most used of these, and keeps the page
  you are on at the top of the menu if you like.
* **Legacy interface** — prefer the old one? The Look button, or Settings → Look → Interface, brings back how RetroPilot looked up to
  version 0.21: rounded cards, the menu with all groups open, the old Home. Every newer page works in it, and one click brings the new look back.
* **Quick to reach** — Search (Ctrl+K) finds pages, games, settings, arcade games and fonts, and starts with the pages you opened last;
  Home shows those too. Chrome and Edge can install RetroPilot as an app with its own icon (Settings → Phones and password).
* **Small in memory** — pages load when they are opened, the MCP server loads when a program first uses it, and unused memory is given
  back every ten minutes. Settings → Memory shows what is in use.
* **Opening** — a short film while the app loads: eight to choose from, a different one each time, or none. Settings → Look also sets
  how often and how long it plays, music, and your own line in it. Any key or a tap skips it.
* **Arcade** — twelve small games made for RetroPilot that run in the browser, on a keyboard or a phone, with your best scores,
  medals, and a game of the day that is the same for everyone.
* **Toy box** — a tune maker (saves a WAV), a PETSCII drawing pad and a title maker (save a PNG), and the one-line maze.
* **C64 handbook** — BASIC commands, useful POKEs, keys, file types, colours, history, and a quiz.
* **Gallery** — screenshots and recordings: view, share, download, use a screenshot as cover art.
* **Cover art** — real box art and title screens from the libretro thumbnails collection (~2,800 C64
  titles), CSDB screenshots that pass a quality check, and otherwise the best in‑game frame captured while
  you play (loading/BASIC screens are skipped). Library → **🖼 Find cover art** fills in existing titles; a
  cover you choose yourself is never replaced. Set `COVER_ART_ONLINE=false` to never look for covers online.
* **Offline mode** — Settings → Internet: one switch that keeps the whole app off the internet, with a list of everything that
  uses it. Your C64, your phones, and an AI model on your own computer keep working. (`OFFLINE_MODE=true` in `.env` does the same.)
* **OBS** — add a Browser Source with `http://<host>:8064/stream-view` for a chrome‑free picture + sound.
* **Gamepad** — a USB/Bluetooth controller navigates the app (D‑pad/stick, A select, B back, Start =
  Display) and drives the remote Ultimate menu; on firmware with network input it's the C64 joystick.
* **Logs** — full audit log (source, command, intent, REST calls, result, duration), recent REST calls,
  hints, diagnostics download.
* **Assembly64** — read `server.json` (FTP, read‑only), generate an entry for a Home Assembly 64 server,
  browse such a server and import files into the library.

### Natural‑language commands

Rule‑based parsing handles (no AI needed): *Play/Load/Launch X*, *Search/Find X*, *Put disk 2 in*,
*Next/Previous disk*, *Reset the C64*, *Reboot*, *Power off* (asks to confirm), *Pause/Resume*,
*Open/Close the menu*, *What's on the menu?*, *Menu down*, *Press return/F1/run stop*, *Type SYS 49152
[and press return]*, *Press fire on joystick 2*, *Hold up and fire*, *Use joystick port 1*, *Release all*,
*Play the SID file Commando*, *Play the MOD Space Debris*, *Launch this PRG* (the title open in the UI),
*What's mounted?*, *What's playing?*, *Show device info*. *Which games are only on my cartridge?*,
*Prepare a save disk for this game*, *Why won't disk two mount?*, *Preview installing my favorites*,
*Load my project without running it* (asks to confirm). Unknown phrasing falls through to the optional LLM.
