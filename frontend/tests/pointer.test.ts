import assert from 'node:assert/strict'
import { test } from 'node:test'
import '../public/emulator/pointer.js'

const { placeOnC64 } = (globalThis as unknown as { C64Pointer: { placeOnC64: (x: number, y: number, box: object, video: object) => { x: number; y: number } | null } }).C64Pointer
const pal = { aspect: 384 / 272, width: 384, height: 272 }, ntsc = { aspect: 384 / 247, width: 384, height: 247 }

test('the corners of the C64 picture, without scaling', () => {
  const box = { left: 0, top: 0, width: 384, height: 272 }
  assert.deepEqual(placeOnC64(32, 35, box, pal), { x: 0, y: 0 })
  assert.deepEqual(placeOnC64(351, 234, box, pal), { x: 159, y: 199 })
  assert.equal(placeOnC64(31, 100, box, pal), null)
  assert.equal(placeOnC64(100, 235, box, pal), null)
  assert.deepEqual(placeOnC64(32, 23, { ...box, height: 247 }, ntsc), { x: 0, y: 0 })
})

test('twice as large, moved, and with bars at the sides or above', () => {
  assert.deepEqual(placeOnC64(10 + 2 * 132, 20 + 2 * 95, { left: 10, top: 20, width: 768, height: 544 }, pal), { x: 50, y: 60 })
  assert.deepEqual(placeOnC64(100 + 132, 95, { left: 0, top: 0, width: 584, height: 272 }, pal), { x: 50, y: 60 })
  assert.deepEqual(placeOnC64(132, 50 + 95, { left: 0, top: 0, width: 384, height: 372 }, pal), { x: 50, y: 60 })
})
