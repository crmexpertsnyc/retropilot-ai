// Copies the EmulatorJS player and its VICE C64 core from node_modules into public/emulator so the
// console serves them itself (works offline, over Tailscale, and without any third-party CDN).
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { stripRoms, un7z, zip } from './c64-roms.mjs'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')
const player = join(root, 'node_modules/@emulatorjs/emulatorjs/data')
const core = join(root, 'node_modules/@emulatorjs/core-vice_x64sc')
const out = join(root, 'public/emulator/data')

if (!existsSync(player) || !existsSync(core)) {
  console.warn('[copy-emulator] EmulatorJS is not installed; skipping (run npm install)')
  process.exit(0)
}
rmSync(out, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }) // Windows: files may be briefly locked
cpSync(player, out, { recursive: true })
mkdirSync(join(out, 'cores/reports'), { recursive: true })
const romPlaces = {}
// Only the single-threaded builds: threads need cross-origin isolation headers the console does not send.
for (const f of readdirSync(core)) {
  if (!f.endsWith('-wasm.data') || f.includes('-thread')) continue
  // The core comes with the C64's original ROMs. They stay out of the pages; free ones take their place.
  const files = un7z(readFileSync(join(core, f)), join(player, 'compression/extract7z.js'))
  const name = Object.keys(files).find((n) => n.endsWith('.wasm'))
  const { wasm, places } = stripRoms(files[name])
  writeFileSync(join(out, 'cores', f), zip({ ...files, [name]: wasm }))
  romPlaces[f] = places
}
cpSync(join(root, 'vendor/open-roms'), join(out, 'roms'), { recursive: true })
writeFileSync(join(out, 'roms/places.json'), JSON.stringify(romPlaces))
cpSync(join(core, 'reports'), join(out, 'cores/reports'), { recursive: true })
{ // browsers keep the core until this value changes: make them forget the one with the ROMs
  const report = join(out, 'cores/reports/vice_x64sc.json')
  const about = JSON.parse(readFileSync(report, 'utf8'))
  writeFileSync(report, JSON.stringify({ ...about, buildStart: `${about.buildStart} without ROMs` }))
}

// Fixes for EmulatorJS 4.2.3, applied to the copy. Each names what breaks without it.
function fix(file, what, edits, must = false) {
  const path = join(out, 'src', file)
  let src = readFileSync(path, 'utf8')
  if (!edits.every(([from]) => src.includes(from))) {
    if (must) throw new Error(`[copy-emulator] ${what} not applied: EmulatorJS changed, and nothing starts without it`)
    console.warn(`[copy-emulator] ${what} fix not applied: EmulatorJS changed, check it by hand`)
    return
  }
  for (const [from, to] of edits) src = src.replace(from, () => to)
  writeFileSync(path, src)
}

// Multi-disk games (.m3u) build the Disks menu before the settings store exists, so starting them fails with
// "Cannot set properties of undefined (setting 'disk')".
fix('emulator.js', 'disk-menu', [
  ['setupDisksMenu() {', 'setupDisksMenu() { this.allSettings ||= {}; this.settings ||= {}; // c64-console fix'],
])
// e.gamepadIndex is the browser's number for the pad, not its place in the list: a pad numbered 1 or 2 with no pad 0
// threw an error, and that stopped all gamepad input for the rest of the game.
const padKey = 'this.gamepad.gamepads[e.gamepadIndex].id + "_" + this.gamepad.gamepads[e.gamepadIndex].index'
fix('emulator.js', 'gamepad-number', [
  [`this.gamepadSelection[i] = ${padKey};`, 'this.gamepadSelection[i] = this.gamepadKey(e.gamepadIndex);'],
  [`this.gamepadSelection.indexOf(${padKey});`, 'this.gamepadSelection.indexOf(this.gamepadKey(e.gamepadIndex));'],
  ['    gamepadEvent(e) {', `    gamepadKey(index) { // c64-console fix
        const pad = this.gamepad.gamepads.find((p) => p && p.index === index);
        return pad ? pad.id + "_" + pad.index : "";
    }
    gamepadEvent(e) {`],
])
fix('gamepad.js', 'gamepad-loop', [
  ['        this.updateGamepadState();\n', '        try { this.updateGamepadState(); } catch (err) { console.warn("gamepad:", err); } // c64-console fix\n'],
])
// The core has no ROMs: write them into its memory before the C64 is switched on. window.EJS_c64Roms = { kernal: url, … }
// names ROM files of the console's owner. BASIC and KERNAL belong together: both from the owner, or both free.
fix('emulator.js', 'c64-roms', [
  ['            this.startGame();\n        })();', '            if (await this.loadC64Roms()) this.startGame();\n        })();'],
  ['            if (!this.debug) {\n                const result = await this.storage.core.get(filename);',
    '            this.romCore = filename;\n            if (!this.debug) {\n                const result = await this.storage.core.get(filename);'],
  ['    initGameCore(js, wasm, thread) {', `    async loadC64Roms() { // c64-console
        try {
            const get = async (url) => {
                const r = await fetch(url);
                if (!r.ok) throw new Error(url + ": " + r.status);
                return r;
            };
            const base = this.config.dataPath + "roms/";
            const places = (await (await get(base + "places.json")).json())[this.romCore];
            const own = window.EJS_c64Roms || {};
            for (const kind in places) {
                const free = ["basic", "kernal", "chargen"].includes(kind);
                const mine = own[kind] && (!["basic", "kernal"].includes(kind) || (own.basic && own.kernal));
                if (!mine && !free) continue; // there is no free ROM for the disk drives
                const rom = new Uint8Array(await (await get(mine ? own[kind] : base + kind + ".bin")).arrayBuffer());
                for (const [at, size] of places[kind]) {
                    if (rom.length !== size) throw new Error(kind + " has the wrong size");
                    this.Module.HEAPU8.set(rom, at);
                }
            }
            return true;
        } catch (e) {
            console.error("C64 ROMs:", e);
            this.startGameError("The C64's system ROMs could not be loaded");
            return false;
        }
    }
    initGameCore(js, wasm, thread) {`],
], true)
console.log('[copy-emulator] EmulatorJS + VICE core copied to public/emulator/data')
