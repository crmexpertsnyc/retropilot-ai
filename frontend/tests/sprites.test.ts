import assert from 'node:assert/strict'
import test from 'node:test'
import { COLOR_NAMES, filled, flipped, line, moved, ownPictures, withDot } from '../src/services/sprites.ts'
import { notes } from '../src/services/tune.ts'

const rows = ['..2', '.2.', '2..']

test('drawing changes one dot and nothing outside the picture', () => {
  assert.deepEqual(withDot(rows, 0, 0, '1'), ['1.2', '.2.', '2..'])
  assert.equal(withDot(rows, 2, 0, '2'), rows)
  assert.equal(withDot(rows, 3, 0, '1'), rows)
  assert.equal(withDot(rows, 0, -1, '1'), rows)
  assert.deepEqual(line(0, 0, 3, 1), [[0, 0], [1, 0], [2, 1], [3, 1]])
  assert.deepEqual(line(2, 2, 2, 2), [[2, 2]])
})

test('fill, mirror and move', () => {
  assert.deepEqual(filled(rows, 0, 0, '3'), ['332', '32.', '2..'])
  assert.equal(filled(rows, 2, 0, '2'), rows)
  assert.deepEqual(flipped(rows), ['2..', '.2.', '..2'])
  assert.deepEqual(moved(rows, 1, 0), ['...', '..2', '.2.'])
  assert.deepEqual(moved(rows, -1, 0), ['.2.', '2..', '...'])
  assert.deepEqual(moved(rows, 0, 1), ['...', '..2', '.2.'])
  assert.deepEqual(moved(rows, 0, -1), ['.2.', '2..', '...'])
})

test('only changed pictures are kept', () => {
  const p = { label: '', mirror: false, color: 'x', original: rows }
  assert.deepEqual(ownPictures([{ ...p, id: 'a', rows }, { ...p, id: 'b', rows: ['...', '...', '...'] }]), { b: '.../.../...' })
  assert.equal(COLOR_NAMES.length, 16)
})

test('a note rings until the next one, at most four steps', () => {
  assert.deepEqual(notes([100, 0, 200, 0, 0, 0, 0, 0], 1), [{ hz: 100, from: 0, to: 2 }, { hz: 200, from: 2, to: 6 }])
  assert.deepEqual(notes([0, 0], 1), [])
})
