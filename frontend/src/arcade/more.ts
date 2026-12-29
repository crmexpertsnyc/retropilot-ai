import { H, W, box, hud, near, text } from './kit.ts'
import type { G, Pad, Sound, World } from './kit.ts'

/** Moves a cursor one field with every press. */
class Cursor {
  x = 0; y = 0; private before = ''
  private cols: number; private rows: number
  constructor(cols: number, rows: number) { this.cols = cols; this.rows = rows }
  step(p: Pad): boolean {
    const dir = p.left ? 'l' : p.right ? 'r' : p.up ? 'u' : p.down ? 'd' : ''
    const fresh = dir !== '' && dir !== this.before
    this.before = dir
    if (!fresh) return false
    this.x = (this.x + (dir === 'r' ? 1 : dir === 'l' ? this.cols - 1 : 0)) % this.cols
    this.y = (this.y + (dir === 'd' ? 1 : dir === 'u' ? this.rows - 1 : 0)) % this.rows
    return true
  }
}

/** Bring the ship down on the pad: slowly, and with fuel left. */
export class Lander implements World {
  score = 0; lives = 3; over = false; private rnd: () => number
  level = 1; x = 0; y = 0; vx = 0; vy = 0; fuel = 0; ground: number[] = []; pad = { from: 0, to: 0 }; wait = 0; burning = false; crashed = false
  constructor(rnd: () => number) { this.rnd = rnd; this.fresh() }
  private fresh() {
    const wide = Math.max(3, 7 - Math.floor(this.level / 2)), from = 3 + Math.floor(this.rnd() * (34 - wide))
    this.pad = { from, to: from + wide }
    let h = 150
    this.ground = Array.from({ length: 40 }, () => (h = Math.max(112, Math.min(188, h + (this.rnd() - 0.5) * 34))))
    const level = Math.max(130, this.ground[from])
    for (let i = from; i < from + wide; i++) this.ground[i] = level
    this.x = 20 + this.rnd() * 270; this.y = 18; this.vx = (this.rnd() - 0.5) * 1.2; this.vy = 0; this.fuel = Math.max(260, 460 - this.level * 25); this.crashed = false
  }
  step(p: Pad) {
    if (this.wait > 0) { if (--this.wait === 0) this.fresh(); return null }
    this.burning = (p.fire || p.up) && this.fuel > 0
    if (this.burning) { this.vy -= 0.036; this.fuel-- }
    if (this.fuel > 0 && p.left !== p.right) { this.vx += p.right ? 0.016 : -0.016; this.fuel -= 0.5 }
    this.vy += 0.015; this.x += this.vx; this.y += this.vy
    if (this.x < 6 || this.x > W - 6) { this.vx = -this.vx * 0.5; this.x = Math.max(6, Math.min(W - 6, this.x)) }
    if (this.y < 14) { this.y = 14; this.vy = Math.max(0, this.vy) }
    const l = Math.floor((this.x - 6) / 8), r = Math.min(39, Math.floor((this.x + 5) / 8))
    if (this.y + 6 < Math.min(...this.ground.slice(Math.max(0, l), r + 1))) return null
    this.burning = false; this.wait = 70
    if (l >= this.pad.from && r < this.pad.to && this.vy < 0.75 && Math.abs(this.vx) < 0.5) {
      this.y = this.ground[this.pad.from] - 6
      this.score += 50 + Math.floor(this.fuel / 5); this.level++
      return 'good'
    }
    this.crashed = true
    this.lives--; this.over = this.lives <= 0
    return 'bad'
  }
  draw(g: G) {
    box(g, 0, 0, 0, W, H)
    for (let i = 0; i < 50; i++) box(g, i % 4 ? 11 : 15, (i * 97) % W, 14 + (i * 53) % 110, 1, 1)
    this.ground.forEach((h, i) => { box(g, 11, i * 8, h, 8, H); box(g, 12, i * 8, h, 8, 2) })
    box(g, 7, this.pad.from * 8, this.ground[this.pad.from], (this.pad.to - this.pad.from) * 8, 3)
    const { x, y } = this
    if (this.crashed) for (let i = 0; i < 12; i++) box(g, i % 2 ? 8 : 7, x + Math.cos(i * 2.4) * i * 1.4, y + Math.sin(i * 2.4) * i, 3, 3)
    else {
      box(g, 15, x - 3, y - 6, 6, 3); box(g, 1, x - 5, y - 3, 10, 5); box(g, 6, x - 2, y - 2, 4, 3); box(g, 15, x - 6, y + 2, 2, 4); box(g, 15, x + 4, y + 2, 2, 4)
      if (this.burning) box(g, this.fuel % 4 < 2 ? 7 : 8, x - 2, y + 3, 4, 4 + this.fuel % 3)
    }
    box(g, 0, 0, 0, W, 12); hud(g, this); text(g, 'FUEL', 100, 2, 12)
    box(g, 11, 136, 3, 60, 5); box(g, this.fuel > 100 ? 5 : 2, 136, 3, Math.max(0, Math.min(60, this.fuel / 7)), 5)
    if (!this.wait) text(g, this.vy < 0.75 && Math.abs(this.vx) < 0.5 ? 'SPEED OK' : 'TOO FAST', 4, 16, this.vy < 0.75 && Math.abs(this.vx) < 0.5 ? 5 : 10)
  }
}

/** A ball, two bats. */
export class Rally implements World {
  score = 0; lives = 3; over = false; private rnd: () => number
  me = 88; it = 88; ball = { x: 160, y: 100, vx: 0, vy: 0 }; wait = 50; won = 0
  constructor(rnd: () => number) { this.rnd = rnd }
  step(p: Pad) {
    const v = 3
    this.me = Math.max(14, Math.min(H - 32, this.me + (Number(p.down) - Number(p.up)) * v))
    const b = this.ball
    if (this.wait > 0) { if (--this.wait === 0) { b.vx = -2; b.vy = (this.rnd() - 0.5) * 2.4 } return null }
    const reach = Math.min(2.5, 1.1 + this.won * 0.16), aim = b.vx > 0 ? b.y - 14 : 88
    this.it += Math.max(-reach, Math.min(reach, aim - this.it)); this.it = Math.max(14, Math.min(H - 32, this.it))
    b.x += b.vx; b.y += b.vy
    let sound: Sound | null = null
    if (b.y < 15 || b.y > H - 5) { b.vy = -b.vy; b.y = Math.max(15, Math.min(H - 5, b.y)); sound = 'low' }
    const hit = (bat: number, way: number) => { const fast = Math.min(4.6, Math.abs(b.vx) * 1.05); b.vx = way * fast; b.vy = ((b.y - bat - 14) / 16) * fast * 0.9 }
    if (b.vx < 0 && b.x < 18 && b.x > 8 && near(8, b.y - 2, 8, 4, 8, this.me, 8, 28)) { hit(this.me, 1); this.score++; sound = 'tick' }
    if (b.vx > 0 && b.x > W - 18 && b.x < W - 8 && near(W - 16, b.y - 2, 8, 4, W - 16, this.it, 8, 28)) { hit(this.it, -1); sound = 'tick' }
    if (b.x > 0 && b.x < W) return sound
    const mine = b.x >= W
    this.ball = { x: 160, y: 100, vx: 0, vy: 0 }; this.wait = 50
    if (mine) { this.won++; this.score += 10; return 'good' }
    this.lives--; this.over = this.lives <= 0
    return 'bad'
  }
  draw(g: G) {
    box(g, 5, 0, 0, W, H); box(g, 0, 0, 0, W, 12); box(g, 13, 0, 12, W, 2); box(g, 13, 0, H - 2, W, 2)
    for (let y = 18; y < H; y += 12) box(g, 13, 159, y, 2, 6)
    box(g, 1, 8, this.me, 8, 28); box(g, 0, W - 16, this.it, 8, 28); box(g, 7, this.ball.x - 3, this.ball.y - 3, 6, 6)
    hud(g, this); text(g, `WON ${this.won}`, 132, 2, 13)
  }
}

/** Five by five switches; each one turns itself and its neighbours. */
export class Grid implements World {
  score = 0; lives = 1; over = false; private rnd: () => number
  level = 0; lit: boolean[] = []; at = new Cursor(5, 5); time = 0; all = 1; rest = 0
  constructor(rnd: () => number) { this.rnd = rnd; this.fresh() }
  private turn(x: number, y: number) {
    for (const [a, b] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) if (x + a >= 0 && x + a < 5 && y + b >= 0 && y + b < 5) { const i = (y + b) * 5 + x + a; this.lit[i] = !this.lit[i] }
  }
  private fresh() {
    this.level++
    this.lit = Array<boolean>(25).fill(true)
    // Made by pressing different switches of a finished board, so there is always a way back.
    const all = Array.from({ length: 25 }, (_, i) => i)
    while (this.lit.every(Boolean)) for (let n = 0; n < Math.min(9, 1 + this.level); n++) { const i = all.splice(Math.floor(this.rnd() * all.length), 1)[0]; this.turn(i % 5, Math.floor(i / 5)) }
    this.all = this.time = 60 * (40 + this.level * 10)
  }
  step(p: Pad) {
    if (this.rest > 0) { if (--this.rest === 0) this.fresh(); return null }
    const moved = this.at.step(p)
    if (--this.time <= 0) { this.over = true; this.lives = 0; return 'bad' }
    if (!p.hit) return moved ? 'tick' : null
    this.turn(this.at.x, this.at.y)
    if (!this.lit.every(Boolean)) return 'low'
    this.score += this.level * 10 + Math.floor(this.time / 60); this.rest = 50
    return 'good'
  }
  draw(g: G) {
    box(g, 6, 0, 0, W, H); box(g, 0, 0, 0, W, 12)
    for (let i = 0; i < 25; i++) {
      const x = 73 + (i % 5) * 35, y = 21 + Math.floor(i / 5) * 35, on = this.lit[i]
      if (this.at.x === i % 5 && this.at.y === Math.floor(i / 5)) box(g, 1, x - 2, y - 2, 34, 34)
      box(g, 0, x, y, 30, 30); box(g, on ? 9 : 11, x + 4, y + 12, 22, 16); box(g, on ? 2 : 11, x + 2, y + 9, 26, 3); box(g, on ? 2 : 11, x + 8, y + 5, 14, 4)
      box(g, on ? 7 : 0, x + 7, y + 15, 6, 6); box(g, on ? 7 : 0, x + 17, y + 15, 6, 6)
    }
    hud(g, this, `LEVEL ${this.level}`); box(g, 11, 100, 3, 120, 5); box(g, this.time < 900 ? 2 : 7, 100, 3, 120 * this.time / this.all, 5)
  }
}

const SIGNS = ['183c7effff7e3c18', '66ffffff7e3c1800', '3c42a581a599423c', 'ff818181ff18187e', '1818187eff7e3c66', '7effc3c3ffffff7e', '0f0f0c0c0c7cfc78', '103070ff70301000', 'aa55aa55aa55aa55']
const TONES = [7, 2, 13, 3, 8, 14, 4, 5, 10]
/** Nine pairs, face down. */
export class Pairs implements World {
  score = 0; lives = 0; over = false; private rnd: () => number
  level = 0; cards: { sign: number; open: boolean; done: boolean }[] = []; at = new Cursor(6, 3); shut = 0
  constructor(rnd: () => number) { this.rnd = rnd; this.fresh() }
  private fresh() {
    this.level++; this.lives = Math.max(9, 17 - this.level * 2)
    const signs = Array.from({ length: 18 }, (_, i) => i >> 1)
    for (let i = 17; i > 0; i--) { const k = Math.floor(this.rnd() * (i + 1)); [signs[i], signs[k]] = [signs[k], signs[i]] }
    this.cards = signs.map((sign) => ({ sign, open: false, done: false }))
  }
  step(p: Pad) {
    if (this.shut > 0) {
      if (--this.shut === 0) { if (this.cards.every((c) => c.done)) this.fresh(); else this.cards.forEach((c) => { c.open = c.done }) }
      return null
    }
    const moved = this.at.step(p), card = this.cards[this.at.y * 6 + this.at.x]
    if (!p.hit || card.open) return moved ? 'tick' : null
    card.open = true
    const two = this.cards.filter((c) => c.open && !c.done)
    if (two.length < 2) return 'one'
    if (two[0].sign === two[1].sign) {
      two.forEach((c) => { c.done = true }); this.score += 10
      if (this.cards.every((c) => c.done)) { this.score += this.lives * 5; this.shut = 60 }
      return 'good'
    }
    this.lives--; this.shut = 48; this.over = this.lives <= 0
    return this.over ? 'bad' : 'low'
  }
  draw(g: G) {
    box(g, 0, 0, 0, W, H)
    this.cards.forEach((c, i) => {
      const x = 14 + (i % 6) * 50, y = 22 + Math.floor(i / 6) * 58
      if (this.at.x === i % 6 && this.at.y === Math.floor(i / 6)) box(g, 1, x - 3, y - 3, 48, 56)
      box(g, c.open ? 15 : 6, x, y, 42, 50)
      if (!c.open) { box(g, 14, x + 4, y + 4, 34, 42); box(g, 6, x + 7, y + 7, 28, 36); return }
      box(g, 0, x + 4, y + 8, 34, 34)
      for (let r = 0; r < 8; r++) for (let b = 0; b < 8; b++) if (parseInt(SIGNS[c.sign].slice(r * 2, r * 2 + 2), 16) & (128 >> b)) box(g, TONES[c.sign], x + 5 + b * 4, y + 9 + r * 4, 4, 4)
    })
    hud(g, this, `TRIES ${this.lives}`)
  }
}
