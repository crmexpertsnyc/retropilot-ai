import assert from 'node:assert/strict'
import test from 'node:test'
import { gameKind, listWith } from '../src/services/gameKinds.ts'
import { GUESTS, laneSeconds, mix, share } from '../src/services/lanePlan.ts'
import type { LaneLevel } from '../src/services/lanePlan.ts'

const level = (who: LaneLevel['who']): LaneLevel => ({ name: '', lanes: 4, speed: 100, customers: 12, gap: 100, who, hazards: [], boss: false, scene: 'auto', bonus: 'none', bonus_name: '' })

test('who comes is counted for eight people, as the engine draws them', () => {
  assert.equal(laneSeconds(level(['easy'])), 24)
  assert.deepEqual(GUESTS.map((k) => share(level(['easy', 'easy', 'hurried']), k)), [6, 2, 0, 0, 0, 0, 0, 0, 0])
  assert.deepEqual(mix(level(['easy']), 'vip', 2), ['easy', 'easy', 'easy', 'easy', 'easy', 'easy', 'vip', 'vip'])
  assert.deepEqual(new Set(mix(level(['easy', 'vip']), 'hurried', 8)), new Set(['hurried']))
  for (const n of [0, 3, 8, 99]) assert.equal(mix(level(['easy', 'hurried', 'vip']), 'easy', n).length, 8)
  assert.equal(mix(level(['easy']), 'easy', 0).filter((k) => k === 'easy').length, 0)
})

test('power-ups and logo can be named', () => {
  const kind = gameKind('service-lanes')
  assert.ok(kind.texts.some(([k]) => k === 'logo_line'))
  assert.deepEqual(kind.lists.filter(([k]) => k === 'boost_names').map(([, label, n, max]) => [label(0), n, max]), [['Power-up: double points', 5, 18]])
})

test('texts of a design', () => {
  assert.equal(gameKind('unknown'), gameKind('space-shooter'))
  assert.deepEqual(listWith(['A', 'B'], 1, ''), ['A'])
  assert.deepEqual(listWith([], 1, 'B'), ['', 'B'])
  assert.deepEqual(listWith(['A'], 0, ''), [])
})

test('the five other kinds have names and shares like the first four', () => {
  const names = gameKind('service-lanes').lists.filter(([k]) => k === 'guest_names' || k === 'extra_names')
  assert.equal(names.reduce((n, [, , count]) => n + count, 0), GUESTS.length)
  assert.equal(share({ ...level(['easy']), who: mix(level(['easy']), 'ghost', 3) }, 'ghost'), 3)
})
