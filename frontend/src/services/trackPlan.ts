/** Tracks of a racing game, one letter for each cell. The rules are those of the engine's model.py and engine.asm: whoever changes one changes all three. */
export interface Track { name: string; look: string; laps: number; rivals: number; pace: number; goal: number; tank: number; rows: string[] }

export const COLS = 20, CELL = 16, MAX_TRACKS = 8, FEWEST = 60, MOST = 160, MOST_TOGETHER = 1200, MAX_LAPS = 5, MAX_RIVALS = 6, FEWEST_TANK = 20, MOST_TANK = 240
export const CELLS: [letter: string, label: string][] = [
  ['-', 'Road'], ['.', 'Ground'], ['+', 'Boost'], ['f', 'Fuel'], ['o', 'Oil'], ['i', 'Slippery road'], ['T', 'Tree'], ['H', 'House'], ['w', 'Water'],
]
export const LOOKS: [string, string][] = [
  ['auto', 'One that fits the name'], ['country', 'Country'], ['desert', 'Desert'], ['snow', 'Snow'], ['city', 'City at night'], ['coast', 'Coast'],
]
const ORDER = LOOKS.slice(1).map(([k]) => k)
/** What names make a track look like, as in design.py. */
const NAMED: [string, RegExp][] = [
  ['snow', /\bsnow\w*|\bwinter\b|\bfrozen\b|\barctic\b|\balps?\b|\bglaciers?\b/i],
  ['desert', /\bdeserts?\b|\bcanyons?\b|\bcactus\b|\bdunes?\b|\bwestern\b/i],
  ['city', /\bcit(?:y|ies)\b|\bstreets?\b|\bdowntown\b|\bnight\b|\bneon\b|\bnew york\b/i],
  ['coast', /\bcoast\w*|\bbeach(?:es)?\b|\bislands?\b|\bsea(?:side)?\b|\bpalms?\b|\btropical\b/i],
  ['country', /\bcountry\w*|\bforests?\b|\bwoods?\b|\bfields?\b|\bmeadows?\b|\bhills?\b|\bgreen\b/i],
]
export function lookOf(track: Track, n: number, game: string): string {
  if (track.look !== 'auto') return track.look
  const found = NAMED.map(([look, words]) => [words.exec(track.name)?.index ?? 99, look] as const).filter(([i]) => i < 99).sort((a, b) => a[0] - b[0])
  return found[0]?.[1] ?? (game === 'auto' ? ORDER[n % ORDER.length] : game)
}

/** Draws a square of `size` cells around a place. The same rows come back when nothing changes. */
export function withPen(rows: string[], x: number, y: number, letter: string, size = 1): string[] {
  const half = (size - 1) / 2, a = Math.max(0, x - half), b = Math.min(COLS, x + half + 1)
  if (y < 0 || y >= rows.length || a >= b) return rows
  let changed = false
  const next = rows.map((r, i) => {
    if (Math.abs(i - y) > half) return r
    const now = r.slice(0, a) + letter.repeat(b - a) + r.slice(b)
    changed ||= now !== r
    return now
  })
  return changed ? next : rows
}
/** Ten more or fewer rows from this one on: a longer piece repeats its first row. */
export function resized(rows: string[], at: number, by: 10 | -10): string[] {
  if (rows.length + by > MOST || rows.length + by < FEWEST) return rows
  if (by > 0) return [...rows.slice(0, at + 1), ...Array.from({ length: by }, () => rows[at].replace(/[o+f]/g, '-')), ...rows.slice(at + 1)]
  const from = Math.min(at, rows.length + by)
  return [...rows.slice(0, from), ...rows.slice(from - by)]
}
export const mirrored = (rows: string[]) => rows.map((r) => [...r].reverse().join(''))
export const plainTrack = (n = 100): string[] => Array.from({ length: n }, () => '......-------.......')

const results = new WeakMap<Track, Result>()
/** How the studio's own driver does on this track. */
export function raced(t: Track): Result {
  const known = results.get(t) ?? race(t)
  results.set(t, known)
  return known
}
/** Why a track can't be built. The words are those of problem() in design.py. */
export function verdict(t: Track): string {
  const { bad } = lineOf(t.rows)
  if (bad.length) return `There is no road of three cells all the way around: look at row ${bad.slice(0, 4).map((n) => n + 1).join(', ')}${bad.length > 4 ? ' and more' : ''}.`
  const { place, dry } = raced(t)
  if (place > t.goal && dry) return `Too hard: the studio’s own driver ran out of fuel at row ${dry}. A larger tank or more fuel on the road helps.`
  return place > t.goal ? `Too hard: the studio’s own driver came in ${placeName(place)} of ${t.rivals + 1}, and ${placeName(t.goal)} place is needed. Slower rivals help.` : ''
}
export const clock = (steps: number) => `${Math.floor(steps / 3000)}:${String(Math.floor(steps / 50) % 60).padStart(2, '0')}`
const PLACES = ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th']
export const placeName = (n: number) => PLACES[n - 1]

// ---------------------------------------------------------------- the rules
const TILES = '.-io+fTHw'
const GROUND = 0, ICE = 2, OIL = 3, PAD = 4, FUEL = 5, TREE = 6
const TOP = 0x400, FAST = 0x560, SLOW = 0x180, ACC = 0x0a, PUSH = 0x30, LESS = 0x28, BRAKE = 0x20, DRAG = 0x06
const SIDE = [0x20, 0x70, 0xa8, 0xc8, 0xe0, 0xf8, 0x110, 0x128, 0x140, 0x140, 0x140]
const GRIP = 0x30, SLIP = 0x06, CRASH = 50, SAFE = 60, SPIN = 36, BOOST = 45, WAIT = 12, LOW = 4, HIGH = 155, KNOCK = 0x180, REST = 16
const LANES = [-8, 8, 0, 8, -8, 0], GRID = 30
const UP = 1, DOWN = 2, LEFT = 4, RIGHT = 8, FIRE = 16

/** The way the rivals take, one place for each row, and the rows where the road is missing or too narrow. */
export interface Line { at: number[]; bad: number[] }
const lines = new WeakMap<string[], Line>()
export function lineOf(rows: string[]): Line {
  const known = lines.get(rows)
  if (known) return known
  const n = rows.length, wide = COLS - 2, solid = '.THw'
  const price = rows.map((r) => Array.from({ length: wide }, (_, i) => {
    const c = i + 1
    let cost = 0
    for (let k = 0; k < 3; k++) {
      const x = r[c - 1 + k]
      cost += 'THw'.includes(x) ? 4000 : x === '.' ? 400 : x === 'o' ? (k === 1 ? 12 : 5) : x === 'i' ? 1 : 0
    }
    const near = solid.includes(r[Math.max(0, c - 2)]) || solid.includes(r[Math.min(COLS - 1, c + 2)])
    return cost + (near ? 0.7 : 0) - (r[c] === '+' ? 2.5 : r[c] === 'f' ? 20 : 0)
  }))
  let best = [...price[0]]
  const back: number[][] = []
  for (let i = 1; i < 3 * n; i++) {
    const now: number[] = [], from: number[] = []
    for (let c = 0; c < wide; c++) {
      let cost = best[c], at = c
      if (c && best[c - 1] + 1.6 < cost) { cost = best[c - 1] + 1.6; at = c - 1 }
      if (c < wide - 1 && best[c + 1] + 1.6 < cost) { cost = best[c + 1] + 1.6; at = c + 1 }
      now.push(cost + price[i % n][c])
      from.push(at)
    }
    best = now
    back.push(from)
  }
  let c = best.indexOf(Math.min(...best))
  const all = [c]
  for (const from of back.reverse()) { c = from[c]; all.push(c) }
  const way = all.reverse().slice(n, 2 * n).map((x) => x + 1)
  const line = {
    at: way.map((x, i) => Math.max(x * 8, Math.min(x * 8 + 7, Math.floor([-2, -1, 0, 1, 2].reduce((sum, d) => sum + way[(i + d + n) % n] * 8 + 4, 0) / 5)))),
    bad: way.flatMap((x, i) => [...rows[i].slice(x - 1, x + 2)].some((l) => solid.includes(l)) ? [i] : []),
  }
  lines.set(rows, line)
  return line
}

export interface Rival { x: number; row: number; sub: number; frac: number; dist: number; lane: number; speed: number; lap: number; wait: number }
/** Everything that moves in one race. */
export class Race {
  x: number; vx = 0; speed = 0; frac = 0; dist = 0; row = 0; sub = 0; lap = 0
  boost = 0; spin = 0; crash = 0; safe = 0; crashes = 0; dry = 0; steps = 0; finished = false
  tank: number; readonly full: number
  readonly cars: Rival[]; readonly line: number[]; readonly n: number; readonly laps: number
  private readonly cells: number[]
  constructor({ rows, laps, rivals, pace, tank }: Pick<Track, 'rows' | 'laps' | 'rivals' | 'pace' | 'tank'>) {
    this.full = this.tank = tank ?? 0 // a track from before has none
    this.cells = [...rows.join('')].map((l) => TILES.indexOf(l))
    this.line = lineOf(rows).at
    this.n = rows.length
    this.laps = laps
    this.x = this.line[0] << 8
    this.cars = Array.from({ length: rivals }, (_, i) => {
      const dist = GRID * (i + 1), row = Math.floor(dist / CELL)
      return { x: this.line[row] + LANES[i], row, sub: dist % CELL, frac: 0, dist, lane: LANES[i], speed: 0x240 + pace * 0x22 + i * 0x0c, lap: 0, wait: 0 }
    })
  }
  get place() { return 1 + this.cars.filter((c) => c.dist > this.dist).length }
  cell(row: number, x: number) { return this.cells[row * COLS + (x >> 3)] }

  step(joy: number) {
    if (this.finished) return
    this.steps++
    if (this.crash) {
      if (!--this.crash) { this.x = this.line[this.row] << 8; this.vx = this.speed = 0; this.safe = SAFE }
    } else if (!this.hits()) {
      this.drive(joy)
      if (this.finished) return
    }
    for (const c of this.cars) this.rival(c)
  }
  private hits(): boolean {
    if (this.safe) { this.safe--; return false }
    const row = this.sub >= 8 ? (this.row + 1) % this.n : this.row, px = this.x >> 8
    if (this.cell(row, px - 3) < TREE && this.cell(row, px + 3) < TREE) return false
    this.crash = CRASH
    this.boost = this.spin = this.speed = 0
    this.crashes++
    return true
  }
  private drive(joy: number) {
    const on = this.cell(this.row, this.x >> 8)
    if (on === OIL && !this.spin && !this.safe) this.spin = SPIN
    if (on === PAD) this.boost = BOOST
    if (on === FUEL) this.tank = this.full
    if (this.boost) this.boost--
    const empty = this.full && !this.tank && !this.boost
    const top = on === GROUND || on >= TREE || empty ? SLOW : this.boost ? FAST : TOP
    if (this.spin) {
      this.spin--
      if (this.speed >= 0x100) this.speed -= DRAG
    } else if (this.speed > top) this.speed = Math.max(top, this.speed - LESS)
    else if (joy & DOWN) this.speed = Math.max(0, this.speed - BRAKE)
    else if (joy & (UP | FIRE) || this.boost) this.speed = Math.min(top, this.speed + (this.boost ? PUSH : ACC))
    else this.speed = Math.max(0, this.speed - DRAG)
    if (!this.spin) {
      const most = SIDE[this.speed >> 7], want = joy & LEFT ? -most : joy & RIGHT ? most : 0, grip = on === ICE ? SLIP : GRIP
      this.vx = this.vx < want ? Math.min(want, this.vx + grip) : Math.max(want, this.vx - grip)
    }
    this.x += this.vx
    if (this.x >> 8 < LOW) { this.x = LOW << 8; this.vx = 0 } else if (this.x >> 8 >= HIGH) { this.x = HIGH << 8; this.vx = 0 }
    this.frac += this.speed
    const d = this.frac >> 8
    this.frac &= 255
    this.dist += d
    this.sub += d
    if (this.sub < CELL) return
    this.sub -= CELL
    if (++this.row === this.n) { this.row = 0; this.finished = ++this.lap === this.laps }
    if (this.tank && !--this.tank && !this.dry) this.dry = this.row + 1
  }
  private rival(c: Rival) {
    if (c.lap === this.laps && c.row >= REST) return
    if (c.wait) c.wait--
    else {
      c.frac += c.speed
      const d = c.frac >> 8
      c.frac &= 255
      c.dist += d
      c.sub += d
      if (c.sub >= CELL) { c.sub -= CELL; if (++c.row === this.n) { c.row = 0; c.lap++ } }
    }
    const away = this.line[c.row] + c.lane - c.x
    if (away) c.x += Math.sign(away) * (Math.abs(away) < 5 ? 1 : 2)
    const rel = c.dist - this.dist, side = (this.x >> 8) - c.x
    if (this.crash || this.safe || Math.abs(rel) >= 20 || Math.abs(side) >= 8) return
    if (rel >= 0) { this.speed = Math.min(this.speed, c.speed - 0x100); this.vx = side >= 0 ? KNOCK : -KNOCK } else { c.wait = WAIT; c.lane = side >= 0 ? -8 : 8 }
  }
}

/** What the studio's driver does now: follows the line, brakes for bends it can't take, and goes around cars. With the tank less than three quarters full it heads for the next pump. */
export function driver(r: Race): number {
  if (r.crash) return 0
  const px = r.x >> 8, { line, n } = r, v = Math.max(r.speed, 0x80) / 256
  let goal = line[(r.row + 1 + Math.floor(v / 2)) % n]
  const ahead = r.cars.filter((c) => { const d = c.dist - r.dist; return d > -12 && d < 110 && (c.speed < r.speed || d < 26) })
  const c = [...ahead].sort((a, b) => a.dist - b.dist).find((x) => Math.abs(x.x - goal) < 11)
  if (c) {
    const free = [c.x - 12, c.x + 12].filter((s) => [-4, 4].every((k) => s + k >= 8 && s + k < 152 && r.cell(c.row, s + k) >= 1 && r.cell(c.row, s + k) < TREE))
    const alone = free.filter((s) => ahead.every((o) => o === c || Math.abs(o.x - s) >= 9 || Math.abs(o.dist - c.dist) > 30))
    const sides = alone.length ? alone : free
    if (sides.length) goal = sides.reduce((a, b) => Math.abs(b - px) < Math.abs(a - px) ? b : a)
  }
  if (r.tank * 4 < r.full * 3) for (let j = 0; j < 8; j++) {
    const pumps = Array.from({ length: COLS }, (_, i) => i * 8 + 4).filter((p) => r.cell((r.row + j) % n, p) === FUEL)
    if (!pumps.length) continue
    const free = pumps.filter((p) => ahead.every((o) => Math.abs(o.x - p) >= 9))
    goal = (free.length ? free : pumps).reduce((a, b) => Math.abs(b - px) < Math.abs(a - px) ? b : a)
    break
  }
  let joy = UP
  for (let j = 2; j < 9; j++) {
    const steps = (j * CELL - r.sub) / v
    if ((Math.abs(line[(r.row + j) % n] - px) - 7) / steps > SIDE[r.speed >> 7] / 256 && r.speed > 0x160) { joy = DOWN; break }
  }
  const off = goal - px - (r.vx * 3 >> 8)
  return joy | (off > 1 ? RIGHT : off < -1 ? LEFT : 0)
}
export interface Result { place: number; steps: number; crashes: number; dry: number }
export function race(t: Pick<Track, 'rows' | 'laps' | 'rivals' | 'pace' | 'tank'>): Result {
  const r = new Race(t)
  while (!r.finished && r.steps < 30_000 && r.crashes <= 40) r.step(driver(r))
  return { place: r.finished ? r.place : t.rivals + 1, steps: r.steps, crashes: r.crashes, dry: r.dry }
}

// ---------------------------------------------------------------- the picture of a cell, as in ground.py
const PAVED = '-io+f', NAMES: Record<string, string> = { '-': 'road', i: 'ice', o: 'oil', '+': 'pad', f: 'fuel' }
/** Which picture a cell gets, and at which sides the road ends there. The next row is above. */
export function tileOf(rows: string[], look: string, i: number, c: number): [name: string, ends: string] {
  const letter = rows[i][c], n = rows.length
  if (!PAVED.includes(letter)) return [letter === 'w' ? 'water' : `${letter === 'T' ? 'tree' : letter === 'H' ? 'house' : 'ground'}_${look}`, '']
  const sides = [['n', rows[(i + 1) % n][c]], ['s', rows[(i + n - 1) % n][c]], ['w', rows[i][c - 1] ?? '.'], ['e', rows[i][c + 1] ?? '.']]
  return [i === 0 && letter === '-' ? 'start' : NAMES[letter], sides.filter(([, x]) => !PAVED.includes(x)).map(([k]) => k).join('')]
}
/** 16 rows of 8 dots: "." ground, 1 road, 2 shade, 3 light. */
export function dotsOf(tile: string[], ends: string): string[] {
  const dots = tile.map((r) => [...r])
  for (let y = 0; y < 16; y++) {
    const kerb = y & 8 ? '3' : '2'
    if (ends.includes('w')) dots[y][0] = kerb
    if (ends.includes('e')) dots[y][7] = kerb
  }
  for (const [v, h] of ['nw', 'ne', 'sw', 'se']) {
    if (!ends.includes(v) || !ends.includes(h)) continue
    for (let y = 0; y < 16; y++) for (let x = 0; x < 8; x++) {
      const far = (v === 'n' ? y : 15 - y) + 2 * (h === 'w' ? x : 7 - x)
      if (far < 14) dots[y][x] = '.'
      else if (far < 17) dots[y][x] = y & 8 ? '3' : '2'
    }
  }
  return dots.map((r) => r.join(''))
}
