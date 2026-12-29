import assert from 'node:assert/strict'
import { test } from 'node:test'
import { GAMES } from '../src/arcade/games.ts'
import { GOALS, NO_DAILY, dailyOf, dayOf, medalOf, nextMedal, played, readDaily, seeded, streakOf } from '../src/arcade/medals.ts'
import { PETS, PET_H, PET_W, SPRITES, drawPet, petAt } from '../src/scene/pet.ts'
import { SAVERS, bounce, drawSaver, saverDue } from '../src/scene/saver.ts'

test('every game has three medals that get harder', () => {
  assert.deepEqual(Object.keys(GOALS).sort(), GAMES.map((g) => g.id).sort())
  for (const [id, [b, s, g]] of Object.entries(GOALS)) {
    assert.ok(0 < b && b < s && s < g, id)
    assert.deepEqual([medalOf(id, b - 1), medalOf(id, b), medalOf(id, s), medalOf(id, g + 9)], [null, 'bronze', 'silver', 'gold'])
    assert.deepEqual(nextMedal(id, 0), { medal: 'bronze', at: b })
    assert.equal(nextMedal(id, g), null)
  }
  assert.equal(medalOf('nothing', 999), null)
})

test('the game of the day: the same for everyone, another one tomorrow, harder at the weekend, never the one that needs a keyboard', () => {
  const first = dayOf(new Date(2026, 11, 28, 12)), seen = new Set<string>() // a Monday
  for (let d = first; d < first + 11; d++) {
    const a = dailyOf(d)
    assert.deepEqual(a, dailyOf(d))
    assert.notEqual(a.id, dailyOf(d + 1).id)
    assert.notEqual(a.id, 'typein')
    seen.add(a.id)
  }
  assert.equal(seen.size, 11)
  for (let i = 0; i < 7; i++) { const a = dailyOf(first + i); assert.equal(a.goal, GOALS[a.id][i > 4 ? 1 : 0]) }
  const run = (n: number) => { const r = seeded(n); return [r(), r(), r()] }
  assert.deepEqual(run(5), run(5))
  assert.ok(run(0).every((v) => v > 0 && v < 1))
})

test('days in a row: one day missed begins again, trying more often counts once, a bad store is empty', () => {
  const day = 20000, goal = (d: number) => dailyOf(d).goal
  let d = played(NO_DAILY, day, goal(day) - 1)
  assert.deepEqual([d.best, d.won, streakOf(d, day)], [goal(day) - 1, 0, 0])
  d = played(d, day, goal(day)); d = played(d, day, 1)
  assert.deepEqual([d.best, d.streak, d.won], [goal(day), 1, day])
  d = played(d, day + 1, goal(day + 1)); d = played(d, day + 1, goal(day + 1) + 5)
  assert.deepEqual([d.streak, streakOf(d, day + 1), streakOf(d, day + 2), streakOf(d, day + 3)], [2, 2, 2, 0])
  d = played(d, day + 5, goal(day + 5))
  assert.deepEqual([d.streak, d.most], [1, 2])
  assert.deepEqual(readDaily({ best: 'x', won: -4, streak: null }), NO_DAILY)
  assert.deepEqual(readDaily(null), NO_DAILY)
})

test('the pet stays in its room, sleeps at night until it is stroked, and every drawing has the right size', () => {
  for (const [id] of PETS) for (const [pose, rows] of Object.entries(SPRITES[id])) {
    assert.equal(rows.length, PET_H, `${id} ${pose}`)
    for (const r of rows) assert.match(r, /^[.0-9a-f]{16}$/, `${id} ${pose}: ${r}`)
  }
  for (let s = 0; s < 120; s += 0.1) { const p = petAt(s, 56, 12); assert.ok(p.x >= 0 && p.x + PET_W <= 72); assert.notEqual(p.pose, 'sleep') }
  assert.equal(petAt(5, 56, 2).pose, 'sleep')
  assert.notEqual(petAt(5, 56, 2, 3).pose, 'sleep')
  assert.ok(petAt(5, 56, 12, 0.2).up > 0 && petAt(5, 56, 12, 1.5).up === 0)
})

function pen() {
  let n = 0
  const g = new Proxy({} as Record<string, unknown>, { get: (t, k) => (k in t ? t[k as string] : (...a: unknown[]) => { if (k === 'fillRect') { n++; assert.ok(a.every((v) => Number.isFinite(v)), `${a}`) } }), set: (t, k, v) => { t[k as string] = v; return true } })
  return { g: g as unknown as CanvasRenderingContext2D, count: () => n }
}
test('every screen saver draws at any time and size; it begins only when nobody is there', () => {
  for (const [id] of SAVERS) for (const s of [0, 9, 55, 7201]) for (const [W, H] of [[90, 170], [360, 200], [640, 270]]) {
    const p = pen()
    drawSaver(id, { g: p.g, W, H, s, name: 'RETROPILOT', now: new Date(2026, 0, 1, 23, 59) })
    assert.ok(p.count() > 0, id)
  }
  const p = pen(); drawPet(p.g, 'dog', 72, 22, petAt(3, 56, 12, 1), 3); assert.ok(p.count() > 50)
  assert.deepEqual([0, 5, 10, 15, 20, 25].map((v) => bounce(v, 10)), [0, 5, 10, 5, 0, 5])
  assert.equal(bounce(7, -3), 0)
  assert.deepEqual([saverDue(0, 1e9, false), saverDue(5, 299999, false), saverDue(5, 300000, false), saverDue(5, 1e9, true)], [false, false, true, false])
})
