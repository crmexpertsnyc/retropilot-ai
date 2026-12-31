import assert from 'node:assert/strict'
import test from 'node:test'
import { gameKind } from '../src/services/gameKinds.ts'
import { doors, lookOf, mistake, movedSigns, plainRoom, summary, tidy, withBlock } from '../src/services/platformPlan.ts'
import type { PlatformLevel } from '../src/services/platformPlan.ts'

const level = (rooms: string[][], more: Partial<PlatformLevel> = {}): PlatformLevel => ({ name: '', theme: 'auto', time: 150, speed: 100, rooms, ...more })
const all = (rooms: string[][]) => rooms.map((r) => r.join(''))

test('a level always has one start and one door', () => {
  const rooms = tidy([plainRoom(), plainRoom()])
  assert.equal(rooms[0][8][1], 'P')
  assert.equal(rooms[1][8][18], 'E')
  const three = tidy([rooms[0], rooms[0], rooms[1], plainRoom()])
  assert.deepEqual(all(three).map((r) => [r.split('P').length - 1, r.split('E').length - 1]), [[1, 0], [0, 0], [0, 0], [0, 1]])
  assert.deepEqual(all(tidy([rooms[0]])).map((r) => [r.includes('P'), r.includes('E')]), [[true, true]])
})

test('drawing the start or the door moves it', () => {
  const rooms = tidy([plainRoom(), plainRoom()])
  const next = withBlock(rooms, 0, 5, 8, 'P')
  assert.equal(next[0][8].indexOf('P'), 5)
  assert.equal(next[0][8].split('P').length, 2)
  assert.equal(withBlock(rooms, 1, 5, 8, 'P'), rooms)
  assert.equal(withBlock(rooms, 0, 5, 8, 'E'), rooms)
  assert.equal(withBlock(rooms, 0, 1, 8, '#'), rooms) // the start can't be painted over
  assert.equal(withBlock(rooms, 0, 20, 8, '#'), rooms)
  assert.equal(withBlock(rooms, 0, 3, 3, '=')[0][3], '...=' + '.'.repeat(16))
  assert.equal(rooms[0][3], '.'.repeat(20))
})

test('what is too much is said', () => {
  const rooms = tidy([plainRoom()])
  assert.equal(mistake(level(rooms)), '')
  const crowd = Array.from({ length: 7 }, (_, i) => i).reduce((r, i) => withBlock(r, 0, i * 2 + 3, 5, 'f'), rooms)
  assert.match(mistake(level(crowd)), /6 enemies/)
  assert.match(mistake(level(withBlock(rooms, 0, 0, 5, 'm'))), /3 blocks wide/)
  assert.match(mistake(level(withBlock(withBlock(rooms, 0, 6, 5, 'u'), 0, 7, 5, '#'))), /3 blocks wide/)
  const lift = level(withBlock(withBlock(rooms, 0, 6, 5, 'u'), 0, 12, 5, 'H'))
  assert.equal(mistake(lift), '')
  assert.equal(summary(lift), 'no keys, no coins, 1 moving platform, no enemies')
  assert.equal(summary(level(withBlock(rooms, 0, 4, 4, 'K'))), '1 key, no coins, no enemies')
})

test('the look follows the name, then the game', () => {
  const rooms = tidy([plainRoom()])
  assert.equal(lookOf(level(rooms, { name: 'THIN ICE' }), 0, 'auto'), 'snow')
  assert.equal(lookOf(level(rooms), 2, 'auto'), 'castle')
  assert.equal(lookOf(level(rooms), 2, 'works'), 'works')
  assert.equal(lookOf(level(rooms, { theme: 'cave', name: 'THIN ICE' }), 0, 'auto'), 'cave')
  assert.equal(gameKind('platformer').levels, 'Levels')
})

test('signs move with their screens', () => {
  const signs = [1, 2, 3].map((screen) => ({ screen, row: 1, col: 2, text: `S${screen}`, color: 7 }))
  const is = (x: typeof signs) => x.map((s) => `${s.text}@${s.screen}`)
  assert.deepEqual(is(movedSigns(signs, 1, 'add')), ['S1@1', 'S2@2', 'S3@4'])
  assert.deepEqual(is(movedSigns(signs, 1, 'copy')), ['S1@1', 'S2@2', 'S3@4', 'S2@3'])
  assert.deepEqual(is(movedSigns(signs, 1, 'delete')), ['S1@1', 'S3@2'])
})

test('a level that scrolls has rules of its own', () => {
  const foes = plainRoom().map((r, i) => i === 8 ? '....w..w..w..w......' : r)
  const rooms = tidy([foes, foes])
  assert.equal(mistake(level(rooms)), '')
  assert.match(mistake(level(rooms), true), /together/)
  const long = tidy(Array.from({ length: 8 }, plainRoom))
  assert.match(mistake(level(long)), /at most 5/)
  assert.equal(mistake(level(long), true), '')
  assert.match(mistake(level(tidy([plainRoom()]), { signs: [{ screen: 1, row: 1, col: 17, text: 'LONG TEXT', color: 7 }] }), true), /over the edge/)
  assert.equal(lookOf(level([], { name: 'New York nights' }), 0, 'auto'), 'city')
})

test('a level has at most two hidden doors', () => {
  let rooms = tidy([plainRoom(), plainRoom()])
  for (const x of [5, 9]) rooms = withBlock(rooms, 0, x, 8, 'D')
  assert.equal(doors(level(rooms)), 2)
  assert.equal(mistake(level(rooms), true), '')
  assert.match(summary(level(rooms)), /2 hidden doors$/)
  assert.match(mistake(level(withBlock(rooms, 1, 5, 8, 'D')), true), /at most 2 hidden doors/)
})
