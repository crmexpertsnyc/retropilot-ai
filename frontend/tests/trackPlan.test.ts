import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { EXAMPLES, gameKind } from '../src/services/gameKinds.ts'
import { Race, clock, dotsOf, lineOf, lookOf, mirrored, plainTrack, race, resized, tileOf, verdict, withPen } from '../src/services/trackPlan.ts'
import type { Track } from '../src/services/trackPlan.ts'

const track = (rows: string[], more: Partial<Track> = {}): Track => ({ name: '', look: 'auto', laps: 3, rivals: 5, pace: 4, goal: 3, tank: 0, rows, ...more })
const read = (path: string) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'))

test('races go as in the studio, number for number', () => {
  // written by backend/tests/racing_rules.py
  for (const x of read('./racing-rules.json')) {
    assert.deepEqual(lineOf(x.rows), { at: x.line, bad: x.bad })
    const r = new Race(x)
    for (const [two] of (x.sticks as string).matchAll(/../g)) for (let i = 0; i < 5; i++) r.step(Number(two))
    const cars = r.cars.map((c) => [c.x & 255, c.row, c.sub, c.frac, c.dist, c.lane, c.lap, c.wait])
    assert.deepEqual([r.x, r.vx, r.speed, r.frac, r.dist, r.row, r.sub, r.lap, r.boost, r.spin, r.crash, r.safe, r.tank, ...cars], x.state)
    assert.equal(r.crashes, x.crashes)
    const end = race(x)
    assert.deepEqual([end.place, end.steps, end.crashes, end.dry], x.race)
  }
})

test('the example can be won', () => {
  for (const t of read('../../backend/app/gamestudio/engines/racing/example.json').plan as Track[]) {
    assert.equal(verdict(t), '')
    assert.ok(race(t).place <= t.goal)
  }
})

test('drawing with a pen, and longer and shorter tracks', () => {
  const rows = plainTrack(60)
  assert.equal(verdict(track(rows)), '')
  assert.equal(withPen(rows, 8, 5, '-'), rows)
  const next = withPen(rows, 0, 5, 'w', 3)
  assert.deepEqual([next[3], next[4], next[6]], [rows[3], 'ww....-------.......', 'ww....-------.......'])
  assert.equal(withPen(rows, 5, 60, 'w'), rows)
  assert.equal(resized(rows, 5, -10), rows)
  const long = resized(withPen(rows, 8, 5, 'o'), 5, 10)
  assert.deepEqual([long.length, long.join('').split('o').length], [70, 2])
  assert.equal(resized(long, 69, -10).length, 60)
  assert.equal(resized(plainTrack(160), 0, 10).length, 160)
  assert.equal(mirrored(rows)[0], '.......-------......')
})

test('a road that ends is found', () => {
  let rows = plainTrack(60)
  for (let x = 4; x < 16; x++) rows = withPen(rows, x, 20, '.')
  assert.match(verdict(track(rows)), /three cells.*row 21\./)
  assert.match(verdict(track(plainTrack(60), { pace: 9, goal: 1, laps: 1 })), /Too hard.*1st place/)
  assert.equal(clock(3 * 3000 + 7 * 50), '3:07')
})

test('a car without fuel crawls to the next pump', () => {
  const pump = (at: number) => withPen(plainTrack(100), 9, at, 'f', 3)
  assert.equal(race(track(pump(50), { tank: 110 })).dry, 0)
  const thirsty = race(track(pump(50), { tank: 30 }))
  assert.equal(thirsty.dry, 31)
  assert.ok(thirsty.steps > race(track(pump(50), { tank: 110 })).steps)
  assert.match(verdict(track(pump(50), { tank: 30 })), /ran out of fuel at row 31\./)
  assert.equal(race(track(pump(50))).dry, 0)
})

test('pictures of cells, looks and words', () => {
  const rows = plainTrack(60)
  assert.deepEqual(tileOf(rows, 'snow', 5, 6), ['road', 'w'])
  assert.deepEqual(tileOf(rows, 'snow', 0, 12), ['start', 'e'])
  assert.deepEqual(tileOf(rows, 'snow', 5, 0), ['ground_snow', ''])
  const cut = dotsOf(Array(16).fill('11111111'), 'nw')
  assert.deepEqual([cut[0], cut[15]], ['.......2', '31111111'])
  assert.equal(lookOf(track(rows, { name: 'RED CANYON' }), 0, 'auto'), 'desert')
  assert.equal(lookOf(track(rows), 7, 'auto'), 'snow')
  assert.equal(lookOf(track(rows), 1, 'city'), 'city')
  assert.equal(gameKind('racing').levels, 'Tracks')
  assert.ok(EXAMPLES['c64-racing'])
})
