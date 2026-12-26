// Copies the EmulatorJS player and its VICE C64 core from node_modules into public/emulator so the
// console serves them itself (works offline, over Tailscale, and without any third-party CDN).
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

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
// Only the single-threaded builds: threads need cross-origin isolation headers the console does not send.
for (const f of readdirSync(core)) {
  if (f.endsWith('-wasm.data') && !f.includes('-thread')) cpSync(join(core, f), join(out, 'cores', f))
}
cpSync(join(core, 'reports'), join(out, 'cores/reports'), { recursive: true })

// Fixes for EmulatorJS 4.2.3, applied to the copy; fixes.json says what breaks without each. The Windows app uses the same list
// when it downloads the player (backend/app/services/browser_play.py).
for (const { file, what, edits } of JSON.parse(readFileSync(join(root, 'public/emulator/fixes.json'), 'utf8'))) {
  const path = join(out, 'src', file)
  let src = readFileSync(path, 'utf8')
  if (!edits.every(([from]) => src.includes(from))) {
    console.warn(`[copy-emulator] ${what} fix not applied: EmulatorJS changed, check it by hand`)
    continue
  }
  for (const [from, to] of edits) src = src.replace(from, () => to)
  writeFileSync(path, src)
}
console.log('[copy-emulator] EmulatorJS + VICE core copied to public/emulator/data')
