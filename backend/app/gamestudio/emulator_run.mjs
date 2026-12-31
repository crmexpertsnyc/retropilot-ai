// Runs one PRG in the project's own VICE x64sc core (EmulatorJS) in a browser without a window, and writes down what
// happened. Started by emulator.py:  node emulator_run.mjs <job.json>
// job: { prg, player, out, pal, chrome, steps: [{ do, ... }], seconds }
// Everything is served from this computer to this computer; the page can reach nothing else.
import { createServer } from 'node:http'
import { readFileSync, writeFileSync, existsSync, statSync } from 'node:fs'
import { createRequire } from 'node:module'
import { execSync } from 'node:child_process'
import { createInterface } from 'node:readline'
import { extname, join, resolve, sep } from 'node:path'

const job = JSON.parse(readFileSync(process.argv[2], 'utf8'))
const require = createRequire(import.meta.url)
function playwright() {
  const places = [process.env.GAME_STUDIO_PLAYWRIGHT, 'playwright', 'playwright-core']
  for (const p of places) { try { if (p) return require(p) } catch { /* next */ } }
  return require(join(execSync('npm root -g', { encoding: 'utf8' }).trim(), 'playwright'))
}
const { chromium } = playwright()
// a question to emulator.py, one line each way
const answers = createInterface({ input: process.stdin })[Symbol.asyncIterator]()
const ask = async (what) => {
  process.stdout.write(JSON.stringify(what) + '\n')
  return JSON.parse((await answers.next()).value)
}

const PAGE = `<!doctype html><meta charset="utf-8"><style>html,body,#game{margin:0;width:768px;height:544px;background:#000}</style>
<div id="game"></div><script>
window.problems=[];addEventListener('error',e=>problems.push(String(e.message||'')));
addEventListener('unhandledrejection',e=>problems.push(String(e.reason&&e.reason.message||e.reason)));
window.EJS_player='#game';window.EJS_core='vice_x64sc';window.EJS_pathtodata='/data/';window.EJS_gameUrl='/game.prg';
window.EJS_gameName='game';window.EJS_startOnLoaded=true;window.EJS_threads=false;window.EJS_gameID=1;
window.EJS_defaultOptions={vice_joyport:'${job.port === 1 ? 1 : 2}',vice_mapper_a:'JOYSTICK_FIRE',vice_mapper_ru:'RETROK_ESCAPE',
vice_c64_model:'${job.pal === false ? 'C64C NTSC' : 'C64C PAL auto'}',vice_sid_engine:'ReSID',vice_resid_sampling:'fast',
vice_drive_sound_emulation:'disabled',vice_autoloadwarp:'enabled'};
</script><script src="/data/loader.js"></script>`
const TYPES = { '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm' }
const root = resolve(job.player)
const server = createServer((req, res) => {
  const path = decodeURIComponent(new URL(req.url, 'http://x').pathname)
  if (path === '/') return res.writeHead(200, { 'content-type': 'text/html' }).end(PAGE)
  if (path === '/game.prg') return res.writeHead(200, { 'content-type': 'application/octet-stream' }).end(readFileSync(job.prg))
  const file = resolve(join(root, path.replace(/^\/data\//, '')))
  if (!file.startsWith(root + sep) || !existsSync(file) || !statSync(file).isFile()) return res.writeHead(404).end()
  res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' }).end(readFileSync(file))
})
await new Promise((ok) => server.listen(0, '127.0.0.1', ok))
const home = `http://127.0.0.1:${server.address().port}/`

const report = { ok: false, core: 'vice_x64sc (EmulatorJS)', steps: [], problems: [], screenshots: [] }
const stop = Date.now() + (job.seconds || 60) * 1000
let browser
try {
  browser = await chromium.launch({ ...(job.chrome ? { executablePath: job.chrome } : {}), args: ['--autoplay-policy=no-user-gesture-required', '--use-gl=swiftshader', '--enable-unsafe-swiftshader'] })
  report.browser = browser.version()
  const page = await browser.newPage({ viewport: { width: 768, height: 544 } })
  await page.route('**/*', (r) => (r.request().url().startsWith(home) || /^(blob|data):/.test(r.request().url()) ? r.continue() : r.abort()))
  await page.goto(home)
  await page.waitForFunction(() => window.EJS_emulator?.started && window.EJS_emulator.gameManager?.getFrameNum() > 5, null, { timeout: 45000, polling: 100 })
  report.version = await page.evaluate(() => window.EJS_emulator.ejs_version || null)

  // the C64's memory is somewhere in the core's memory: find the game's own mark, and make sure that it is alive
  await page.evaluate((prg) => {
    window.prg = prg
    window.heap = () => window.EJS_emulator.Module.HEAPU8
    window.findRam = () => {
      const h = heap(), found = []
      for (let i = h.indexOf(0x52); i >= 0; i = h.indexOf(0x52, i + 1)) {
        if (h[i + 1] === 0x50 && h[i + 2] === 0x47 && h[i + 3] === 0x53 && h[i + 4] === 1) found.push(i - 0x340)
      }
      return found
    }
    window.look = () => {
      if (window.ram === undefined) return null
      return Array.from(heap().slice(ram + 0x340, ram + 0x340 + 24))
    }
  }, null)
  const read = async () => {
    const t = await page.evaluate(() => look())
    if (!t) return null
    return { state: t[5], frame: t[6] + 256 * t[7], level: t[8], lives: t[9], score: Number(t.slice(10, 16).join('')), pal: !!t[16],
      kills: t[17], bosses: t[18], worst: t[19] * 2, joy: t[20], x: t[21], bossHp: t[22], weapon: t[23] }
  }
  const BUTTON = { fire: 0, up: 4, down: 5, left: 6, right: 7 }
  const held = new Set()
  const press = async (wanted) => {
    const want = new Set(wanted)
    for (const [b, n] of Object.entries(BUTTON)) {
      if (want.has(b) !== held.has(b)) {
        await page.evaluate(([n, d]) => window.EJS_emulator.gameManager.simulateInput(0, n, d), [n, want.has(b) ? 1 : 0])
        want.has(b) ? held.add(b) : held.delete(b)
      }
    }
  }
  const stopKey = async (down) => page.evaluate((d) => window.EJS_emulator.gameManager.simulateInput(0, 23, d ? 0x7fff : 0), down)

  for (const s of job.steps) {
    if (Date.now() > stop) { report.problems.push('The time for this test ran out.'); break }
    const done = { ...s }
    if (s.do === 'find') {
      const until = Date.now() + (s.ms || 30000)
      let ram
      while (ram === undefined && Date.now() < until) {
        const first = await page.evaluate(() => findRam().map((b) => [b, heap()[b + 0x346]]))
        await page.waitForTimeout(150)
        // the picture counter goes on, a little at a time and twice; a buffer that is only being overwritten does not do that
        const alive = await page.evaluate(async (list) => {
          const on = (b, f) => { const h = heap(), d = (h[b + 0x346] - f + 256) & 255; return d > 0 && d < 60 && h[b + 0x345] < 9 && h[b + 0x350] < 2 && h[b + 0x340] === 0x52 }
          const once = list.filter(([b, f]) => on(b, f)).map(([b]) => [b, heap()[b + 0x346]])
          await new Promise((ok) => setTimeout(ok, 150))
          return once.filter(([b, f]) => on(b, f)).map(([b]) => b)
        }, first)
        if (alive.length) ram = alive[0]
      }
      if (ram === undefined) throw new Error('The game did not start: its mark never appeared in the memory of the C64.')
      await page.evaluate((r) => { window.ram = r }, ram)
      const bytes = readFileSync(job.prg)
      const from = job.fixed[0], to = job.fixed[1], at = bytes[0] | (bytes[1] << 8)
      const memory = await page.evaluate(([a, b]) => Array.from(heap().slice(ram + a, ram + b)), [from, to])
      done.sameProgram = memory.every((v, i) => v === bytes[2 + from - at + i])
    } else if (s.do === 'hold') {
      await press(s.keys)
      await page.waitForTimeout(s.ms)
    } else if (s.do === 'stopkey') {
      await stopKey(true); await page.waitForTimeout(120); await stopKey(false); await page.waitForTimeout(120)
    } else if (s.do === 'until') {
      const until = Math.min(stop, Date.now() + s.ms)
      let t = await read()
      const ok = (t) => t && Object.entries(s.is || {}).every(([k, v]) => t[k] === v) && Object.entries(s.least || {}).every(([k, v]) => t[k] >= v)
      while (!ok(t) && Date.now() < until) { await page.waitForTimeout(60); t = await read() }
      done.met = ok(t)
    } else if (s.do === 'play' && s.pilot === 'lanes') {
      // the same simple player as in engines/service_lanes/pilot.py
      const at = Object.fromEntries(s.symbols.map((n) => [n, job.symbols[n]]))
      const until = Math.min(stop, Date.now() + s.ms)
      let t = await read(), fired = false
      while (Date.now() < until && t && t.state === 2 && !(s.least && Object.entries(s.least).every(([k, v]) => t[k] >= v))) {
        const wish = await page.evaluate((y) => {
          const h = heap(), m = (a) => h[ram + a], lane = m(y.lane), lanes = m(y.nlanes), level = m(y.level), wishes = []
          const back = (m(y.lvgtlo + level) + 256 * m(y.lvgthi + level)) / 256
          for (let n = 0; n < lanes; n++) {
            const d = Math.abs(n - lane), steps = Math.min(d, lanes - d) * 10
            const things = [0, 1, 2].map((i) => [m(y.ist + 3 * n + i), m(y.ix + 3 * n + i)])
            const coming = things.filter(([st]) => st === 2).map(([, x]) => (x - 24) / back)
            if (coming.length) wishes.push([Math.min(...coming) - steps - 12, n, false])
            const flying = things.filter(([st]) => st === 1).length
            let out = flying
            for (const i of [0, 1, 2, 3].map((i) => 4 * n + i).sort((a, b) => m(y.cx + a) - m(y.cx + b))) {
              if (!(m(y.cst + i) & 1)) continue
              const need = m(y.cneed + i)
              if (out >= need) { out -= need; continue }
              const kind = m(y.cty + i), now = y.spdlo !== undefined // builds from before engine 1.3.0 have only the table of all levels
              const speed = now ? (m(y.spdlo + kind) + 256 * m(y.spdhi + kind)) / 256 : (m(y.lvsplo + level * 4 + kind) + 256 * m(y.lvsphi + level * 4 + kind)) / 256
              wishes.push([(m(y.cx + i) - 27) / speed - steps - 60 * need, n, coming.length + flying < 3])
              break
            }
          }
          wishes.sort((a, b) => a[0] - b[0])
          let soon = wishes[0]
          if (soon && !soon[2] && soon[0] > 25) soon = wishes.find((w) => w[2]) || soon
          if (!soon) return null
          return soon[1] === lane ? (soon[2] ? 'fire' : null) : (soon[1] - lane + lanes) % lanes <= lanes / 2 ? 'down' : 'up'
        }, at)
        fired = wish === 'fire' && !fired
        await press(wish === 'fire' ? (fired ? ['fire'] : []) : wish ? [wish] : [])
        await page.waitForTimeout(wish === 'fire' ? 45 : 30)
        t = await read()
      }
      await press([])
    } else if (s.do === 'play' && s.pilot === 'plan') {
      // The game's own test player (Python) looks at the C64's memory while the emulator stands still, and gives the joystick for
      // each of the next steps. The page then moves the joystick from picture to picture, by the counter the game keeps.
      const until = Math.min(stop, Date.now() + s.ms)
      const loop = (on) => page.evaluate((v) => window.EJS_emulator.gameManager.functions.toggleMainLoop(v), on)
      let t = await read()
      const there = (t) => (s.least || s.is) && Object.entries(s.least || {}).every(([k, v]) => t[k] >= v) && Object.entries(s.is || {}).every(([k, v]) => t[k] === v)
      while (Date.now() < until && t && t.state === 2 && !there(t)) {
        await loop(0)
        const memory = await page.evaluate(() => {
          let out = ''
          const h = heap().slice(ram, ram + 65536)
          for (let i = 0; i < 65536; i += 8192) out += String.fromCharCode(...h.subarray(i, i + 8192))
          return btoa(out)
        })
        const plan = await ask({ plan: memory })
        const done = page.evaluate(([plan, count, ms]) => new Promise((ok) => {
          const h = heap, gm = window.EJS_emulator.gameManager, from = h()[ram + count], end = performance.now() + ms
          const BITS = [[1, 4], [2, 5], [4, 6], [8, 7], [16, 0]]
          let was = 0
          const set = (now) => { for (const [bit, n] of BITS) if ((was ^ now) & bit) gm.simulateInput(0, n, now & bit ? 1 : 0); was = now }
          const go = () => {
            const n = (h()[ram + count] - from + 256) & 255
            if (n >= plan.length || look()[5] !== 2 || performance.now() > end) { set(0); return ok(n) }
            set(plan[n])
            requestAnimationFrame(go)
          }
          go()
        }), [plan, job.symbols[s.count], Math.max(500, until - Date.now())])
        await loop(1)
        await done
        t = await read()
      }
    } else if (s.do === 'play') {
      // a simple pilot: goes left and right and keeps firing
      const until = Math.min(stop, Date.now() + s.ms)
      let t = await read(), right = true
      while (Date.now() < until && t && t.state === 2 && !(s.least && Object.entries(s.least).every(([k, v]) => t[k] >= v))) {
        if (t.x > 145) right = false
        if (t.x < 28) right = true
        await press([right ? 'right' : 'left', 'fire'])
        await page.waitForTimeout(50)
        t = await read()
      }
      await press([])
    } else if (s.do === 'shot') {
      const data = await page.evaluate(async () => {
        const png = await window.EJS_emulator.gameManager.screenshot()
        return Array.from(png)
      })
      const file = join(job.out, `${s.name}.png`)
      writeFileSync(file, Buffer.from(data))
      report.screenshots.push(`${s.name}.png`)
    }
    done.telemetry = await read()
    report.steps.push(done)
  }
  const f = await page.evaluate(() => window.EJS_emulator.gameManager.getFrameNum())
  await page.waitForTimeout(1000)
  report.fps = (await page.evaluate(() => window.EJS_emulator.gameManager.getFrameNum())) - f
  report.pageProblems = (await page.evaluate(() => window.problems)).filter((p) => p && !/min\.(js|css)/.test(p)).slice(0, 10)
  report.ok = report.problems.length === 0
} catch (e) {
  report.problems.push(String(e && e.message || e).slice(0, 500))
} finally {
  if (browser) await browser.close().catch(() => {})
  server.close()
}
writeFileSync(join(job.out, 'report.json'), JSON.stringify(report, null, 1))
process.stdin.destroy()
