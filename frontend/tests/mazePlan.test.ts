import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { EXAMPLES, gameKind } from '../src/services/gameKinds.ts'
import { SIZE, begin, look, lookOf, plainMaze, ray, walked, withCell } from '../src/services/mazePlan.ts'

const read = (path: string) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'))

test('the page finds the same ways out and the same mistakes as the studio', () => {
  // written by backend/tests/maze_rules.py
  for (const { rows, wrong, steps } of read('./maze-rules.json') as { rows: string[]; wrong: string[]; steps: number }[]) {
    const seen = look(rows)
    assert.equal(seen.way.length, steps)
    const words = wrong.slice(0, 3).join('; ') + (wrong.length > 3 ? `; and ${wrong.length - 3} more` : '')
    assert.equal(seen.wrong.toLowerCase(), words && `${words}.`.replaceAll("'", '’').toLowerCase())
  }
})

test('drawing keeps the outside closed, one start and at most 24 things', () => {
  let rows = plainMaze()
  assert.equal(look(rows).wrong, '')
  assert.ok(rows.length === SIZE && rows.every((r) => r.length === SIZE))
  for (const at of [[0, 3], [15, 15], [-1, 2], [3, 16]]) assert.equal(withCell(rows, at[0], at[1], '.'), rows)
  assert.equal(withCell(rows, 1, 7, '#'), rows, 'the start is not drawn over')
  rows = withCell(rows, 5, 5, 'P')
  assert.equal(rows.join('').split('P').length, 2)
  assert.equal(rows[5][5], 'P')
  for (let i = 0; i < 30; i++) rows = withCell(rows, 1 + i % 14, 9 + Math.floor(i / 14), 'g')
  assert.equal(rows.join('').split('g').length - 1, 24)
  assert.notEqual(withCell(rows, 1, 9, 'h'), rows, 'one thing in place of another')
})

test('from inside: rays meet the next wall, and nobody walks through it', () => {
  const rows = plainMaze(), cells = rows.join(''), eye = begin(rows)
  assert.deepEqual(eye, { x: 1.5, y: 7.5, turn: 0 })
  const hit = ray(cells, eye, 0)
  assert.deepEqual([hit.far, hit.wall, hit.side], [13.5, 'E', true])
  let now = eye
  for (let i = 0; i < 400; i++) now = walked(cells, now, .05)
  assert.ok(now.x > 14 && now.x < 15)
  const door = withCell(withCell(withCell(rows, 3, 6, '#'), 3, 7, 'R'), 3, 8, '#').join('')
  now = eye
  for (let i = 0; i < 60; i++) now = walked(door, now, .05)
  assert.ok(now.x > 4, 'doors open on the page')
})

test('the look follows the name, and the example fits', () => {
  const maze = { name: 'THE OLD TEMPLE', look: 'auto', rows: plainMaze() }
  assert.equal(lookOf(maze, 0, 'auto'), 'ruins')
  assert.equal(lookOf({ ...maze, name: '' }, 1, 'auto'), 'cellar')
  assert.equal(lookOf({ ...maze, look: 'lab' }, 1, 'auto'), 'lab')
  for (const m of read('../../backend/app/gamestudio/engines/maze/example.json').plan) assert.equal(look(m.rows).wrong, '')
  assert.ok(EXAMPLES['c64-maze-shooter'] && gameKind('first-person-shooter').levels === 'Mazes')
})
