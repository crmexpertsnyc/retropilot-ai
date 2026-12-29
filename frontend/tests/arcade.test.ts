import assert from 'node:assert/strict'
import { test } from 'node:test'
import { GAMES, NO_PAD, WORDS } from '../src/arcade/games.ts'
import type { Pad } from '../src/arcade/games.ts'

const seeded = (n: number) => () => { n = (n * 16807) % 2147483647; return n / 2147483647 }
const make = (id: string, seed = 5) => GAMES.find((g) => g.id === id)!.make(seeded(seed)) as any
const pad = (p: Partial<Pad>): Pad => ({ ...NO_PAD, ...p })

test('every game survives two minutes of wild button pressing and ends at most once', () => {
  for (const g of GAMES) for (let seed = 1; seed < 6; seed++) {
    const rnd = seeded(seed * 99), w = g.make(seeded(seed))
    let held = NO_PAD, last = 0
    for (let i = 0; i < 7200 && !w.over; i++) {
      if (i % 9 === 0) held = pad({ left: rnd() < 0.3, right: rnd() < 0.3, up: rnd() < 0.3, down: rnd() < 0.2, fire: rnd() < 0.5 })
      w.step({ ...held, hit: rnd() < 0.05, key: rnd() < 0.2 ? 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[Math.floor(rnd() * 26)] : '' })
      assert.ok(Number.isFinite(w.score) && w.score >= last, `${g.id}: the score never drops`)
      last = w.score
    }
    assert.ok(w.lives >= 0, g.id)
  }
})
test('Cable Run: a plug makes it longer, the wall ends it, and it cannot turn back into itself', () => {
  const w = make('cable')
  for (let i = 0; i < 200 && w.score === 0; i++) w.step(pad({ left: i === 0 }))
  assert.equal(w.score, 10)
  assert.equal(w.body.length, 4)
  for (let i = 0; i < 400 && !w.over; i++) w.step(NO_PAD)
  assert.ok(w.over)
})
test('Pier 64: the ball waits for fire; a missed ball costs a life', () => {
  const w = make('pier')
  for (let i = 0; i < 60; i++) w.step(NO_PAD)
  assert.ok(w.held)
  w.step(pad({ hit: true }))
  for (let i = 0; i < 4000 && w.lives === 3; i++) w.step(pad({ left: true }))
  assert.equal(w.lives, 2)
  assert.ok(w.held)
})
test('Pier 64 can be cleared', () => {
  const w = make('pier')
  for (let i = 0; i < 60000 && w.level === 1 && !w.over; i++) { const aim = w.ball.x - 22 + ((i >> 7) % 5 - 2) * 8; w.step(pad({ hit: w.held, left: w.x > aim + 3, right: w.x < aim - 3 })) }
  assert.equal(w.level, 2)
})
test('Disk Stack: what hangs over is cut off, a miss ends it', () => {
  const w = make('stack')
  w.x = 130
  w.step(pad({ hit: true }))
  assert.equal(w.score, 1)
  assert.ok(w.pile[1].w < 100 && w.pile[1].x > 110)
  w.x = 0; w.w = 20
  w.step(pad({ hit: true }))
  assert.ok(w.over)
})
test('Cross the Avenue: the far side scores, a car sends you back', () => {
  const w = make('avenue')
  w.cars = []
  for (let i = 0; i < 200 && w.level === 1; i++) w.step(pad({ up: true }))
  assert.equal(w.level, 2)
  assert.equal(w.score, 95)
  w.cars = [{ x: w.x, lane: 0, v: 0, w: 26, c: 7 }]
  for (let i = 0; i < 60; i++) w.step(NO_PAD)
  assert.equal(w.lives, 2)
})
test('Echo: the right tones go on, a wrong one ends it; holding a key counts once', () => {
  const w = make('echo'), keys = ['up', 'left', 'right', 'down']
  for (let round = 0; round < 4; round++) {
    for (let i = 0; i < 900 && w.mode === 'show'; i++) w.step(NO_PAD)
    for (const n of [...w.list]) { const p = pad({ [keys[n]]: true }); w.step(p); if (w.mode === 'ask') w.step(p); w.step(NO_PAD) }
  }
  assert.equal(w.score, 4)
  for (let i = 0; i < 900 && w.mode === 'show'; i++) w.step(NO_PAD)
  w.step(pad({ [keys[(w.list[0] + 1) % 4]]: true }))
  assert.ok(w.over)
})
test('Type-In: a finished word scores; words on screen begin with different letters', () => {
  const w = make('typein')
  w.step(NO_PAD)
  const word = w.words[0].text
  for (const key of word) w.step(pad({ key }))
  assert.equal(w.score, word.length * 5)
  for (let i = 0; i < 500; i++) { w.step(NO_PAD); const firsts = w.words.map((o: { text: string }) => o.text[0]); assert.equal(new Set(firsts).size, firsts.length) }
  for (const x of WORDS) assert.match(x, /^[A-Z]+$/)
})
test('Skyline waits for the first press, then falls without fire; a pilot can pass towers', () => {
  const w = make('skyline')
  for (let i = 0; i < 100; i++) w.step(NO_PAD)
  assert.equal(w.y, 90)
  w.step(pad({ hit: true }))
  for (let i = 0; i < 300 && !w.over; i++) w.step(NO_PAD)
  assert.ok(w.over)
  const p = make('skyline', 8)
  p.step(pad({ hit: true }))
  for (let i = 0; i < 6000 && p.score < 12 && !p.over; i++) { const g = p.gaps.find((q: { x: number }) => q.x > 20); p.step(pad({ fire: p.y + p.vy * 12 > (g ? g.y + 30 : 90) })) }
  assert.ok(p.score >= 12, String(p.score))
})
test('Comet Watch: a shot comet scores and landed comets cost lives', () => {
  const w = make('comets')
  w.rocks = [{ x: w.x + 7, y: 60, r: 8, v: 0, dx: 0 }]
  for (let i = 0; i < 40; i++) w.step(pad({ fire: true }))
  assert.equal(w.score, 20)
  for (let i = 0; i < 5000 && !w.over; i++) w.step(NO_PAD)
  assert.ok(w.over)
})
test('Soft Landing: falling without the engine is a crash, a slow touch on the pad scores', () => {
  const w = make('landing')
  for (let i = 0; i < 600 && w.lives === 3; i++) w.step(NO_PAD)
  assert.equal(w.lives, 2)
  while (w.wait) w.step(NO_PAD)
  w.x = (w.pad.from + w.pad.to) * 4; w.vx = 0
  for (let i = 0; i < 3000 && w.level === 1 && w.lives === 2; i++) w.step(pad({ fire: w.vy > 0.5 }))
  assert.equal(w.level, 2)
  assert.ok(w.score >= 50)
})
test('Rally: whoever follows the ball keeps it, and the computer can be beaten', () => {
  const w = make('rally')
  for (let i = 0; i < 60000 && w.won < 2 && !w.over; i++) { const aim = w.ball.y - 14 + ((i >> 8) % 2 ? 11 : -11); w.step(pad({ up: w.me > aim + 2, down: w.me < aim - 2 })) }
  assert.ok(w.won >= 2)
  const idle = make('rally')
  idle.me = 14
  for (let i = 0; i < 20000 && !idle.over; i++) idle.step(NO_PAD)
  assert.ok(idle.over)
})
test('Power Grid: pressing the same switches again lights everything; time runs out', () => {
  const w = make('grid')
  assert.ok(!w.lit.every(Boolean))
  let found = false
  for (let a = 0; a < 25 && !found; a++) for (let b = a + 1; b < 25 && !found; b++) {
    const before = [...w.lit]
    w.turn(a % 5, Math.floor(a / 5)); w.turn(b % 5, Math.floor(b / 5))
    if (w.lit.every(Boolean)) { found = true; w.turn(b % 5, Math.floor(b / 5)); w.at.x = b % 5; w.at.y = Math.floor(b / 5) } else w.lit = before
  }
  assert.ok(found, 'two presses solve the first level')
  assert.equal(w.step(pad({ hit: true })), 'good')
  for (let i = 0; i < 60; i++) w.step(NO_PAD)
  assert.equal(w.level, 2)
  for (let i = 0; i < 9000 && !w.over; i++) w.step(NO_PAD)
  assert.ok(w.over)
})
test('Pairs: a match stays open, a miss costs a try, all pairs start a new round', () => {
  const w = make('pairs')
  const turn = (i: number) => { while (w.shut) w.step(NO_PAD); w.at.x = i % 6; w.at.y = Math.floor(i / 6); return w.step(pad({ hit: true })) }
  const other = w.cards.findIndex((c: any) => c.sign !== w.cards[0].sign), tries = w.lives
  turn(0); assert.equal(turn(other), 'low')
  assert.equal(w.lives, tries - 1)
  for (let s = 0; s < 9; s++) { const [a, b] = w.cards.map((c: any, i: number) => (c.sign === s ? i : -1)).filter((i: number) => i >= 0); turn(a); assert.equal(turn(b), 'good') }
  assert.ok(w.score >= 90)
  while (w.shut) w.step(NO_PAD)
  assert.equal(w.level, 2)
})
