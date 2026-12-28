import assert from 'node:assert/strict'
import test from 'node:test'
import { mixes, moved, places, seconds, wave } from '../src/services/levelPlan.ts'
import type { Wave } from '../src/services/levelPlan.ts'

const at = (v: Partial<Wave>) => places(wave(v)).map((x) => Math.round(x * 148 + 12))

test('the picture of a wave shows the places the engine uses (see STARTS in backend/tests/test_gamestudio.py)', () => {
  assert.deepEqual(at({ count: 6, formation: 'row' }), [23, 48, 73, 98, 123, 148])
  assert.deepEqual(at({ enemies: ['hunter'], count: 5, formation: 'sides' }), [22, 149, 22, 149, 22])
  assert.deepEqual(at({ enemies: ['weaver'], count: 7, formation: 'stairs-right' }), [54, 66, 78, 90, 102, 114, 102])
  assert.deepEqual(at({ enemies: ['bruiser'], count: 8, formation: 'stairs-left' }), [149, 124, 99, 74, 49, 24, 49, 74])
  assert.deepEqual(at({ enemies: ['weaver'], count: 3, formation: 'right' }), [117, 117, 117])
  assert.ok(places(wave({ count: 99 })).every((x) => x > 0 && x < 1))
})

test('waves keep their limits', () => {
  assert.equal(wave({ formation: 'row' }, wave({ count: 20 })).count, 6)
  assert.equal(seconds({ speed: 100, fire: 100, boss: false, waves: [wave({ count: 3, gap: 25, pause: 50 }), wave({ formation: 'row', pause: 100 })] }), 4)
  assert.deepEqual(moved([1, 2, 3], 2, -1), [1, 3, 2])
  assert.deepEqual(moved([1, 2, 3], 2, 1), [1, 2, 3])
  assert.equal(mixes(['drifter']).length + 1, mixes(['drifter', 'bruiser']).length)
})
