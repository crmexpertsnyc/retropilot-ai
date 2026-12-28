# Hardware compatibility

For games of the space shooter engine 1.3.0 and the service lanes engine 1.0.0. States are the ones the app uses.

| Target | State | Evidence |
|---|---|---|
| VICE x64sc, PAL | Emulator validated | 50 pictures a second, controls, pause, hits |
| VICE x64sc, NTSC | Emulator validated | 60 pictures a second, controls, pause, hits |
| Commodore 64 Ultimate | Not tested | Start and check are built; tried on the simulator only |
| Ultimate 64, 1541 Ultimate | Not tested | The same REST call is used; memory reading may differ |
| Commodore 64 with a disk drive | Not tested | Should load from the D64; no fast loader is used |
| TeensyROM | Not tested | The PRG can be copied with the app's Files page |

## Test on a real C64 (about 15 minutes)

1. Connect the C64 in the app and save what runs on it.
2. Game Studio: open the game, press "Start on my C64". The page says whether the same program runs there.
3. Plug a joystick into port 2. Play to the first boss. Listen to all three voices and the effects.
4. Look for flicker, torn sprites near the score line, and wrong colors.
5. Press RUN/STOP twice. Lose all ships. Start again.
6. Save a playtest for "Commodore 64 Ultimate", also when it was bad.
7. With a real drive: copy the D64 to a disk and load it with `LOAD"*",8,1`. Make a new high score, wait until SAVING is gone,
   switch off, load again: the score is still there. On an Ultimate, mount the D64 so that it can be written.
