import assert from 'node:assert/strict'
import { test } from 'node:test'
import { gameKind, listWith, question } from '../src/services/gameKinds.ts'

const shooter = { engine: 'c64-space-shooter', studio: 'arcade' }, lanes = { engine: 'c64-service-lanes', studio: 'arcade' }, jump = { engine: 'c64-platformer', studio: 'platform' }

test('a person is asked only when words and choice disagree, or words fit several studios', () => {
  assert.equal(question([], ''), '')
  assert.equal(question([shooter], ''), '')
  assert.equal(question([shooter, lanes], ''), '')
  assert.equal(question([jump, shooter], ''), 'several')
  assert.equal(question([], 'platform'), '')
  assert.equal(question([shooter], 'platform'), 'other')
  assert.equal(question([shooter, jump], 'platform'), '')
})

test('an unknown kind of game still has a form, and lists lose empty ends', () => {
  assert.equal(gameKind('nothing').levels, gameKind('space-shooter').levels)
  assert.deepEqual(listWith(['a', 'b'], 1, ''), ['a'])
})
