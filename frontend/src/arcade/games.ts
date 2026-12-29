/**
 * The arcade: small games of our own, 320 by 200 dots in C64 colours. Each game is a world that moves in steps of
 * 1/60 second and can draw itself; nothing here knows the page, so the rules can be tested.
 */
export interface Pad { left: boolean; right: boolean; up: boolean; down: boolean; fire: boolean; /** fire went down in this step */ hit: boolean; /** a letter typed in this step */ key: string }
export interface World { score: number; lives: number; over: boolean; step(pad: Pad): Sound | null; draw(g: CanvasRenderingContext2D): void }
export type Sound = 'good' | 'bad' | 'tick' | 'low' | 'one' | 'two' | 'three' | 'four'
export interface Game { id: string; name: string; text: string; keys: string; typing?: boolean; make: (rnd?: () => number) => World }

export const INK = ['#000000', '#ffffff', '#9f4e44', '#6abfc6', '#a057a3', '#5cab5e', '#50459b', '#c9d487', '#a1683c', '#6d5412', '#cb7e75', '#626262', '#898989', '#9ae29b', '#887ecb', '#adadad']
export const NO_PAD: Pad = { left: false, right: false, up: false, down: false, fire: false, hit: false, key: '' }
export const W = 320, H = 200

type G = CanvasRenderingContext2D
const box = (g: G, c: number, x: number, y: number, w: number, h: number) => { g.fillStyle = INK[c]; g.fillRect(Math.round(x), Math.round(y), w, h) }
export const text = (g: G, s: string, x: number, y: number, c: number, size = 8) => { g.font = `${size}px unscii8, monospace`; g.textBaseline = 'top'; g.fillStyle = INK[c]; g.fillText(s, Math.round(x), Math.round(y)) }
const hud = (g: G, w: World, right = '') => { text(g, `SCORE ${w.score}`, 4, 2, 7); text(g, right || (w.lives > 0 ? `LIVES ${w.lives}` : ''), 250, 2, 3) }
const near = (ax: number, ay: number, aw: number, ah: number, bx: number, by: number, bw: number, bh: number) => ax < bx + bw && ax + aw > bx && ay < by + bh && ay + ah > by

/** A cable that grows with every plug it reaches. */
class Cable implements World {
  score = 0; lives = 1; over = false; private rnd: () => number
  body = [{ x: 6, y: 6 }, { x: 5, y: 6 }, { x: 4, y: 6 }]; dir = { x: 1, y: 0 }; turns: { x: number; y: number }[] = []; plug = { x: 14, y: 6 }; wait = 0
  constructor(rnd: () => number) { this.rnd = rnd }
  step(p: Pad) {
    const want = p.left ? { x: -1, y: 0 } : p.right ? { x: 1, y: 0 } : p.up ? { x: 0, y: -1 } : p.down ? { x: 0, y: 1 } : null
    const last = this.turns[this.turns.length - 1] ?? this.dir
    // Only a turn to the side counts: straight on changes nothing, and back is not possible.
    if (want && this.turns.length < 2 && want.x * last.x + want.y * last.y === 0) this.turns.push(want)
    if (++this.wait < Math.max(4, 11 - Math.floor(this.score / 50))) return null
    this.wait = 0
    this.dir = this.turns.shift() ?? this.dir
    const head = { x: this.body[0].x + this.dir.x, y: this.body[0].y + this.dir.y }
    const eats = head.x === this.plug.x && head.y === this.plug.y
    const rest = eats ? this.body : this.body.slice(0, -1)
    if (head.x < 0 || head.y < 0 || head.x >= 20 || head.y >= 11 || rest.some((b) => b.x === head.x && b.y === head.y)) { this.over = true; this.lives = 0; return 'bad' }
    this.body = [head, ...rest]
    if (!eats) return null
    this.score += 10
    const free = Array.from({ length: 220 }, (_, i) => ({ x: i % 20, y: Math.floor(i / 20) })).filter((c) => !this.body.some((b) => b.x === c.x && b.y === c.y))
    if (!free.length) { this.over = true; return 'good' }
    this.plug = free[Math.floor(this.rnd() * free.length)]
    return 'good'
  }
  draw(g: G) {
    box(g, 6, 0, 0, W, H); box(g, 0, 0, 0, W, 12)
    for (let i = 0; i < 220; i += 1) if ((i % 20 + Math.floor(i / 20)) % 2) { g.fillStyle = 'rgba(0,0,0,.12)'; g.fillRect((i % 20) * 16, 18 + Math.floor(i / 20) * 16, 16, 16) }
    box(g, 14, 0, 14, W, 2)
    this.body.forEach((b, i) => { box(g, i ? 13 : 1, b.x * 16 + 2, b.y * 16 + 20, 12, 12); if (!i) { box(g, 0, b.x * 16 + 5, b.y * 16 + 23, 2, 3); box(g, 0, b.x * 16 + 9, b.y * 16 + 23, 2, 3) } })
    const p = this.plug
    box(g, 7, p.x * 16 + 3, p.y * 16 + 22, 10, 10); box(g, 8, p.x * 16 + 5, p.y * 16 + 18, 2, 4); box(g, 8, p.x * 16 + 9, p.y * 16 + 18, 2, 4)
    hud(g, this, `LENGTH ${this.body.length}`)
  }
}

/** A tug keeps a ball in play and clears the crates on the pier. */
class Pier implements World {
  score = 0; lives = 3; over = false; private rnd: () => number
  x = 140; ball = { x: 160, y: 160, vx: 0, vy: 0 }; held = true; level = 1; crates: { x: number; y: number; c: number }[] = []
  constructor(rnd: () => number) { this.rnd = rnd; this.fill() }
  private fill() { this.crates = []; for (let r = 0; r < Math.min(7, 3 + this.level); r++) for (let i = 0; i < 10; i++) this.crates.push({ x: 2 + i * 32, y: 22 + r * 11, c: [2, 8, 7, 5, 3, 14, 4][r] }) }
  step(p: Pad) {
    this.x = Math.max(0, Math.min(W - 44, this.x + (Number(p.right) - Number(p.left)) * 4))
    const b = this.ball
    if (this.held) { b.x = this.x + 22; b.y = 176; if (p.hit) { this.held = false; const v = 2 + this.level * 0.25; b.vx = (this.rnd() < 0.5 ? -1 : 1) * v * 0.6; b.vy = -v } return null }
    b.x += b.vx; b.y += b.vy
    let sound: Sound | null = null
    if (b.x < 3 || b.x > W - 3) { b.vx = -b.vx; b.x = Math.max(3, Math.min(W - 3, b.x)) }
    if (b.y < 17) { b.vy = Math.abs(b.vy); b.y = 17 }
    if (b.vy > 0 && b.y > 178 && b.y < 188 && b.x > this.x - 3 && b.x < this.x + 47) {
      const v = Math.min(4.6, Math.hypot(b.vx, b.vy) + 0.03), a = ((b.x - this.x - 22) / 25) * 1.05
      b.vx = Math.sin(a) * v; b.vy = -Math.cos(a) * v; sound = 'tick'
    }
    const i = this.crates.findIndex((c) => near(b.x - 2, b.y - 2, 4, 4, c.x, c.y, 28, 9))
    if (i >= 0) {
      const c = this.crates[i]
      if (b.x - b.vx < c.x || b.x - b.vx > c.x + 28) b.vx = -b.vx; else b.vy = -b.vy
      this.crates.splice(i, 1); this.score += 10; sound = 'good'
      if (!this.crates.length) { this.level++; this.held = true; this.fill() }
    }
    if (b.y > H + 6) { this.lives--; this.held = true; this.over = this.lives <= 0; return 'bad' }
    return sound
  }
  draw(g: G) {
    box(g, 0, 0, 0, W, H); box(g, 6, 0, 190, W, 10)
    for (let i = 0; i < 20; i++) box(g, 14, i * 17 + (this.score % 17), 193 + (i % 3) * 2, 7, 1)
    for (const c of this.crates) { box(g, c.c, c.x, c.y, 28, 9); g.fillStyle = 'rgba(0,0,0,.3)'; g.fillRect(c.x + 2, c.y + 4, 24, 1); g.fillRect(c.x + 13, c.y, 1, 9) }
    box(g, 2, this.x, 182, 44, 7); box(g, 1, this.x, 181, 44, 1); box(g, 15, this.x + 14, 176 + (this.held ? 2 : 0), 14, 6); box(g, 1, this.ball.x - 2, this.ball.y - 2, 4, 4)
    hud(g, this); text(g, `PIER ${this.level}`, 136, 2, 13)
    if (this.held) text(g, 'FIRE TO START', 108, 130, 1)
  }
}

/** Shoot what falls from the sky before it lands. */
class Comets implements World {
  score = 0; lives = 3; over = false; private rnd: () => number
  x = 152; shots: { x: number; y: number }[] = []; rocks: { x: number; y: number; r: number; v: number; dx: number }[] = []; t = 0; cool = 0; safe = 0; flash: { x: number; y: number; t: number }[] = []
  constructor(rnd: () => number) { this.rnd = rnd }
  step(p: Pad) {
    this.t++; this.cool--; this.safe--
    this.x = Math.max(2, Math.min(W - 18, this.x + (Number(p.right) - Number(p.left)) * 2.6))
    let sound: Sound | null = null
    if (p.fire && this.cool <= 0 && this.shots.length < 5) { this.shots.push({ x: this.x + 7, y: 172 }); this.cool = 11; sound = 'tick' }
    if (this.t % Math.max(16, 62 - Math.floor(this.t / 160)) === 0) { const r = 5 + Math.floor(this.rnd() * 3) * 3; this.rocks.push({ x: r + this.rnd() * (W - 2 * r), y: 8, r, v: 0.5 + this.rnd() * 0.6 + this.t / 9000, dx: (this.rnd() - 0.5) * 0.6 }) }
    this.shots.forEach((s) => { s.y -= 4 }); this.rocks.forEach((k) => { k.y += k.v; k.x += k.dx })
    for (const k of this.rocks) {
      const s = this.shots.find((q) => Math.hypot(q.x - k.x, q.y - k.y) < k.r + 3)
      if (s) { s.y = -99; k.r = -k.r; this.score += k.r > -7 ? 30 : k.r > -10 ? 20 : 10; this.flash.push({ x: k.x, y: k.y, t: 12 }); sound = 'good' }
      else if (k.y > 186 || (k.r > 0 && this.safe < 0 && near(k.x - k.r, k.y - k.r, k.r * 2, k.r * 2, this.x, 174, 16, 12))) { k.r = -k.r; this.lives--; this.safe = 70; this.flash.push({ x: k.x, y: Math.min(k.y, 184), t: 24 }); sound = 'bad' }
    }
    this.rocks = this.rocks.filter((k) => k.r > 0); this.shots = this.shots.filter((s) => s.y > 12); this.flash = this.flash.filter((f) => --f.t > 0)
    if (this.lives <= 0) { this.lives = 0; this.over = true }
    return sound
  }
  draw(g: G) {
    box(g, 0, 0, 0, W, H)
    for (let i = 0; i < 40; i++) box(g, i % 3 ? 11 : 15, (i * 83) % W, 14 + ((i * 47) % 165), 1, 1)
    box(g, 5, 0, 188, W, 12)
    for (let i = 0; i < 9; i++) { box(g, 11, 12 + i * 36, 178, 18, 10); box(g, 7, 16 + i * 36, 181, 3, 3); box(g, 7, 23 + i * 36, 181, 3, 3) }
    for (const k of this.rocks) { box(g, 8, k.x - k.r, k.y - k.r / 2, k.r * 2, k.r); box(g, 8, k.x - k.r / 2, k.y - k.r, k.r, k.r * 2); box(g, 10, k.x - k.r / 2, k.y - k.r / 2, k.r, k.r); box(g, 7, k.x - 1, k.y - k.r - 6, 2, 5) }
    for (const s of this.shots) box(g, 7, s.x, s.y, 2, 6)
    for (const f of this.flash) { box(g, f.t % 8 < 4 ? 7 : 10, f.x - f.t / 2, f.y - 1, f.t, 3); box(g, 1, f.x - 1, f.y - f.t / 2, 3, f.t) }
    if (this.safe < 0 || this.safe % 16 < 8) { box(g, 3, this.x, 180, 16, 6); box(g, 1, this.x + 6, 174, 4, 8) }
    hud(g, this)
  }
}

/** Let each disk go at the right moment; what hangs over is cut off. */
class Stack implements World {
  score = 0; lives = 1; over = false
  pile: { x: number; w: number }[] = [{ x: 110, w: 100 }]; x = 0; w = 100; dir = 1; perfect = 0
  step(p: Pad) {
    const v = 1.5 + this.score * 0.035
    this.x += this.dir * v
    if (this.x > W - this.w) { this.x = W - this.w; this.dir = -1 }
    if (this.x < 0) { this.x = 0; this.dir = 1 }
    if (!p.hit) return null
    const top = this.pile[this.pile.length - 1]
    let from = Math.max(this.x, top.x)
    const to = Math.min(this.x + this.w, top.x + top.w)
    if (to - from < 3) { this.over = true; this.lives = 0; return 'bad' }
    let w = to - from, sound: Sound = 'tick'
    if (Math.abs(this.x - top.x) < 3) { from = top.x; w = top.w; sound = 'good'; if (++this.perfect % 4 === 0) w = Math.min(120, w + 8) } else this.perfect = 0
    this.pile.push({ x: from, w }); this.w = w; this.score++
    this.x = this.score % 2 ? W - w : 0; this.dir = this.score % 2 ? -1 : 1
    return sound
  }
  draw(g: G) {
    box(g, [6, 4, 2, 11, 5][Math.floor(this.score / 10) % 5], 0, 0, W, H); box(g, 0, 0, 0, W, 12)
    const show = this.pile.slice(-11), first = this.pile.length - show.length
    show.forEach((d, i) => this.disk(g, d.x, 186 - i * 13, d.w, first + i))
    this.disk(g, this.x, 186 - show.length * 13, this.w, this.pile.length)
    text(g, `DISKS ${this.score}`, 4, 2, 7); if (this.perfect > 1) text(g, `PERFECT X${this.perfect}`, 216, 2, 1)
  }
  private disk(g: G, x: number, y: number, w: number, n: number) { box(g, [3, 7, 10, 13, 14, 1][n % 6], x, y, w, 12); box(g, 0, x + w / 2 - Math.min(12, w / 4), y + 4, Math.min(24, w / 2), 4) }
}

/** Carry disks across the avenue. */
class Avenue implements World {
  score = 0; lives = 3; over = false; private rnd: () => number
  x = 152; row = 0; cool = 0; safe = 0; best = 0; level = 1; cars: { x: number; lane: number; v: number; w: number; c: number }[] = []
  constructor(rnd: () => number) { this.rnd = rnd; this.traffic() }
  private traffic() {
    this.cars = []
    for (let lane = 1; lane <= 8; lane++) { if (lane === 5) continue; const v = (lane % 2 ? 1 : -1) * (0.55 + this.rnd() * 0.7 + this.level * 0.16), n = 2 + (lane % 3 === 0 ? 1 : 0); for (let i = 0; i < n; i++) this.cars.push({ x: (i * 360) / n + this.rnd() * 40, lane, v, w: lane % 4 === 2 ? 44 : 26, c: lane % 4 === 2 ? 5 : [7, 7, 10, 3][Math.floor(this.rnd() * 4)] }) }
  }
  step(p: Pad) {
    this.cool--; this.safe--
    for (const c of this.cars) c.x = ((c.x + c.v + 60) % 420 + 420) % 420 - 60
    let sound: Sound | null = null
    if (this.cool <= 0) {
      const dx = Number(p.right) - Number(p.left), up = p.up || p.fire
      if (up || p.down || dx) {
        this.cool = 9; sound = 'tick'
        if (up) this.row++; else if (p.down) this.row = Math.max(0, this.row - 1); else this.x = Math.max(0, Math.min(W - 16, this.x + dx * 16))
        if (this.row > this.best) { this.best = this.row; this.score += 5 }
      }
    }
    if (this.row >= 9) { this.score += 50; this.level++; this.row = 0; this.best = 0; this.safe = 40; this.traffic(); return 'good' }
    if (this.safe < 0 && this.cars.some((c) => c.lane === this.row && near(this.x + 3, 0, 10, 1, c.x, 0, c.w, 1))) { this.lives--; this.row = 0; this.best = 0; this.safe = 60; this.over = this.lives <= 0; return 'bad' }
    return sound
  }
  draw(g: G) {
    box(g, 0, 0, 0, W, 12); box(g, 11, 0, 12, W, 188)
    const y = (row: number) => 182 - row * 18
    for (const r of [0, 5, 9]) box(g, r === 9 ? 5 : 12, 0, y(r), W, 18)
    for (const r of [2, 3, 4, 7, 8]) for (let i = 0; i < 12; i++) box(g, 15, i * 28 + 4, y(r) + 17, 12, 1)
    for (let i = 0; i < 6; i++) { box(g, 9, 20 + i * 54, y(9) + 6, 4, 10); box(g, 13, 14 + i * 54, y(9), 16, 9) }
    for (const c of this.cars) { box(g, c.c, c.x, y(c.lane) + 3, c.w, 12); box(g, 0, c.x + 5, y(c.lane) + 5, c.w - 10, 8); box(g, c.c, c.x + 8, y(c.lane) + 5, c.w - 16, 8); box(g, 1, c.v > 0 ? c.x + c.w - 2 : c.x, y(c.lane) + 4, 2, 3); box(g, 1, c.v > 0 ? c.x + c.w - 2 : c.x, y(c.lane) + 11, 2, 3) }
    if (this.safe < 0 || this.safe % 16 < 8) { const py = y(this.row); box(g, 10, this.x + 5, py + 1, 6, 5); box(g, 3, this.x + 4, py + 6, 8, 6); box(g, 6, this.x + 5, py + 12, 2, 5); box(g, 6, this.x + 9, py + 12, 2, 5); box(g, 0, this.x + 11, py + 6, 5, 5); box(g, 1, this.x + 13, py + 8, 1, 1) }
    hud(g, this); text(g, `ROUND ${this.level}`, 130, 2, 13)
  }
}

/** Four tones: listen, then play them back, one more each time. */
class Echo implements World {
  score = 0; lives = 1; over = false; private rnd: () => number
  list: number[] = []; at = 0; wait = 40; mode: 'show' | 'ask' = 'show'; lit = -1; litFor = 0; held = false
  constructor(rnd: () => number) { this.rnd = rnd; this.add() }
  private add() { this.list.push(Math.floor(this.rnd() * 4)); this.mode = 'show'; this.at = 0; this.wait = 40 }
  private light(n: number): Sound { this.lit = n; this.litFor = 16; return (['one', 'two', 'three', 'four'] as const)[n] }
  step(p: Pad) {
    if (--this.litFor <= 0) this.lit = -1
    const pressed = p.up ? 0 : p.left ? 1 : p.right ? 2 : p.down ? 3 : -1, fresh = pressed >= 0 && !this.held
    this.held = pressed >= 0
    if (this.mode === 'show') {
      if (--this.wait > 0) return null
      if (this.at === this.list.length) { this.mode = 'ask'; this.at = 0; return null }
      this.wait = Math.max(16, 32 - this.list.length)
      return this.light(this.list[this.at++])
    }
    if (!fresh) return null
    if (pressed !== this.list[this.at]) { this.over = true; this.lives = 0; return 'bad' }
    const sound = this.light(pressed)
    if (++this.at === this.list.length) { this.score++; this.add() }
    return sound
  }
  draw(g: G) {
    box(g, 0, 0, 0, W, H)
    const pads = [[128, 24, 2, 10], [60, 80, 6, 14], [196, 80, 9, 7], [128, 136, 5, 13]]
    pads.forEach(([x, y, dark, lit], i) => { const on = this.lit === i; box(g, on ? 1 : 11, x - 3, y - 3, 70, 56); box(g, on ? lit : dark, x, y, 64, 50); text(g, '↑←→↓'[i], x + 24, y + 17, on ? 0 : 1, 16) })
    text(g, `ROUND ${this.score + 1}`, 4, 2, 7); text(g, this.mode === 'show' ? 'LISTEN' : 'YOUR TURN', 236, 2, this.mode === 'show' ? 3 : 1)
  }
}

export const WORDS = ['PRINT', 'GOTO', 'GOSUB', 'RETURN', 'POKE', 'PEEK', 'INPUT', 'NEXT', 'DATA', 'READ', 'LOAD', 'SAVE', 'RUN', 'LIST', 'SYS', 'FOR', 'THEN', 'DIM', 'RND', 'WAIT', 'SPRITE', 'JOYSTICK', 'CASSETTE', 'BORDER', 'CURSOR', 'RASTER', 'MODEM', 'FLOPPY', 'KEYBOARD', 'MEMORY', 'CARTRIDGE', 'SYNTH', 'PIXEL', 'SCROLL', 'BYTE', 'CHIP']
/** Type the words before they reach the bottom. */
class TypeIn implements World {
  score = 0; lives = 3; over = false; private rnd: () => number
  words: { text: string; x: number; y: number; done: number; v: number }[] = []; t = 0; streak = 0
  constructor(rnd: () => number) { this.rnd = rnd }
  step(p: Pad) {
    if (this.t++ % Math.max(48, 130 - Math.floor(this.t / 90)) === 0) {
      const free = WORDS.filter((w) => !this.words.some((o) => o.text[0] === w[0]))
      if (free.length) { const word = free[Math.floor(this.rnd() * free.length)]; this.words.push({ text: word, x: 8 + Math.floor(this.rnd() * (W - 16 - word.length * 8)), y: 14, done: 0, v: 0.22 + this.t / 40000 }) }
    }
    let sound: Sound | null = null
    for (const w of this.words) w.y += w.v
    if (p.key) {
      const w = this.words.find((o) => o.done > 0) ?? this.words.find((o) => o.text[0] === p.key)
      if (w && w.text[w.done] === p.key) { w.done++; sound = 'tick'; if (w.done === w.text.length) { this.score += w.text.length * 5; this.words = this.words.filter((o) => o !== w); sound = 'good' } } else sound = 'low'
    }
    const landed = this.words.find((w) => w.y > 184)
    if (landed) { this.words = this.words.filter((w) => w !== landed); this.lives--; this.over = this.lives <= 0; return 'bad' }
    return sound
  }
  draw(g: G) {
    box(g, 6, 0, 0, W, H); box(g, 0, 0, 0, W, 12); box(g, 14, 0, 194, W, 6)
    for (const w of this.words) { if (w.done) box(g, 0, w.x - 3, w.y - 2, w.text.length * 8 + 6, 12); text(g, w.text, w.x, w.y, w.y > 150 ? 10 : 14); text(g, w.text.slice(0, w.done), w.x, w.y, 7) }
    hud(g, this)
  }
}

/** Fly through the gaps between the towers. */
class Skyline implements World {
  score = 0; lives = 1; over = false; private rnd: () => number
  y = 90; vy = 0; gaps: { x: number; y: number; passed: boolean }[] = []; t = 0; begun = false
  constructor(rnd: () => number) { this.rnd = rnd }
  step(p: Pad) {
    if (!this.begun) { if (p.hit || p.up) this.begun = true; else return null }
    this.vy += p.fire || p.up ? -0.13 : 0.1
    this.vy = Math.max(-2.2, Math.min(2.4, this.vy)); this.y += this.vy
    if (this.t++ % 105 === 0) this.gaps.push({ x: W, y: 34 + this.rnd() * 84, passed: false })
    let sound: Sound | null = null
    const size = this.size(), v = 1.4 + this.score * 0.02
    for (const q of this.gaps) { q.x -= v; if (!q.passed && q.x < 32) { q.passed = true; this.score++; sound = 'good' } }
    this.gaps = this.gaps.filter((q) => q.x > -34)
    if (this.y < 12 || this.y > 184 || this.gaps.some((q) => near(50, this.y, 22, 8, q.x, 0, 30, 999) && (this.y < q.y || this.y + 8 > q.y + size))) { this.over = true; this.lives = 0; return 'bad' }
    return sound
  }
  private size() { return Math.max(48, 72 - this.score * 0.6) }
  draw(g: G) {
    ;[6, 6, 4, 4, 2, 10, 8].forEach((c, i) => box(g, c, 0, i * 28, W, 28))
    for (let i = 0; i < 14; i++) box(g, 11, ((i * 29 - this.t * 0.3) % 380 + 380) % 380 - 30, 150 - (i * 37) % 40, 22, 60)
    for (const q of this.gaps) { box(g, 0, q.x, 12, 30, q.y - 12); box(g, 0, q.x, q.y + this.size(), 30, H); for (let y = q.y + this.size() + 6; y < H; y += 8) for (let x = 4; x < 26; x += 6) box(g, (y * 3 + x) % 5 < 3 ? 7 : 11, q.x + x, y, 3, 3) }
    box(g, 1, 50, this.y + 2, 20, 5); box(g, 15, 44, this.y - 1, 7, 5); box(g, 3, 64, this.y, 6, 3); box(g, 2, 54, this.y + 7, 10, 2)
    box(g, 0, 0, 0, W, 12); text(g, `TOWERS ${this.score}`, 4, 2, 7)
    if (!this.begun) text(g, 'HOLD FIRE TO CLIMB', 90, 130, 1)
  }
}

export const GAMES: Game[] = [
  { id: 'cable', name: 'Cable Run', text: 'Guide the cable to every plug. It gets longer.', keys: 'Arrow keys', make: (r = Math.random) => new Cable(r) },
  { id: 'pier', name: 'Pier 64', text: 'Clear the crates with one ball and a tugboat.', keys: 'Left and right, Space to start', make: (r = Math.random) => new Pier(r) },
  { id: 'comets', name: 'Comet Watch', text: 'Keep the comets away from the town.', keys: 'Left and right, hold Space to shoot', make: (r = Math.random) => new Comets(r) },
  { id: 'stack', name: 'Disk Stack', text: 'Drop each disk on the pile. One button.', keys: 'Space', make: () => new Stack() },
  { id: 'avenue', name: 'Cross the Avenue', text: 'Carry disks through New York traffic.', keys: 'Arrow keys', make: (r = Math.random) => new Avenue(r) },
  { id: 'echo', name: 'Echo', text: 'Four tones. Listen, then play them back.', keys: 'Arrow keys', make: (r = Math.random) => new Echo(r) },
  { id: 'skyline', name: 'Skyline', text: 'Fly between the towers. One button.', keys: 'Hold Space to climb', make: (r = Math.random) => new Skyline(r) },
  { id: 'typein', name: 'Type-In', text: 'Type the falling words, like a listing from a magazine.', keys: 'Your keyboard', typing: true, make: (r = Math.random) => new TypeIn(r) },
]
