import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { EXAMPLES, gameKind } from '../src/services/gameKinds.ts'
import { lookOf, mistake, plainBoard, positionOf, rowsOf, search, solvedAt, summary, turn, verdict, withCell } from '../src/services/puzzlePlan.ts'
import type { Board } from '../src/services/puzzlePlan.ts'

const board = (rows: string[], more: Partial<Board> = {}): Board => ({ name: '', look: 'auto', hint: '', rows, ...more })
const read = (path: string) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'))
const all = (rows: string[], most?: number) => { const s = search(rows, most); let f = null; while (!f) f = s.go(50); return f }

test('the rules are those of the studio, on boards where everything is next to everything', () => {
  // written by backend/tests/puzzle_rules.py, which the tests of the program for the C64 use too
  for (const { rows, ways, end, at, fewest, sure, some } of read('./puzzle-rules.json')) {
    const p = [...ways as string].reduce((now, way) => turn(now, Number(way)) ?? now, positionOf(rows))
    assert.deepEqual([rowsOf(p), p.at], [end, at])
    const f = all(rows, 3000)
    assert.deepEqual([f.moves?.length ?? null, f.sure], sure ? [fewest, true] : [some, f.moves ? false : f.sure])
  }
})

test('the shortest way of each board in the example leads out', () => {
  for (const { rows } of read('../../backend/app/gamestudio/engines/puzzle/example.json').plan.slice(0, 6)) {
    const f = all(rows)
    assert.equal(verdict(f), '')
    const p = f.moves!.reduce((now, way) => turn(now, way)!, positionOf(rows))
    assert.ok(solvedAt(p))
  }
})

test('drawing keeps one start, one way out and a closed edge', () => {
  const rows = plainBoard()
  assert.equal(all(rows).moves!.length, 15)
  const next = withCell(rows, 5, 3, 'P')
  assert.equal(next.join('').split('P').length, 2)
  assert.equal(next[3][5], 'P')
  assert.equal(next[5][2], '.')
  assert.equal(withCell(rows, 2, 5, '#'), rows) // the start can't be painted over
  assert.equal(withCell(rows, 0, 5, 'i'), rows)
  assert.equal(withCell(rows, 0, 5, ' ')[5][0], ' ')
  assert.equal(withCell(rows, 20, 5, '#'), rows)
})

test('what is wrong is said in words', () => {
  const shut = Array.from({ length: 11 }, (_, y) => y).reduce((r, y) => withCell(r, 10, y, '#'), plainBoard())
  assert.match(verdict(all(shut)), /no way/)
  assert.match(verdict(all(plainBoard(), 20)), /Too big/)
  let gems = plainBoard()
  for (let i = 0; i < 61; i++) gems = withCell(gems, 1 + i % 18, 1 + Math.floor(i / 18), 'o')
  assert.match(mistake(board(gems)), /60 gems/)
  assert.deepEqual([verdict(all(gems)), all(gems).sure], ['', false]) // too many orders to look at, but not hard
  assert.equal(summary(board(withCell(withCell(plainBoard(), 5, 5, 'X'), 6, 6, 'o'))), '1 gem, 1 crate, 1 plate')
})

test('the look follows the name, then the game', () => {
  const rows = plainBoard()
  assert.equal(lookOf(board(rows, { name: 'THE FROZEN GARDEN' }), 0, 'auto'), 'frost')
  assert.equal(lookOf(board(rows), 6, 'auto'), 'frost')
  assert.equal(lookOf(board(rows), 1, 'ruins'), 'ruins')
  assert.equal(lookOf(board(rows, { look: 'station', name: 'FROZEN' }), 0, 'auto'), 'station')
  assert.equal(gameKind('puzzle').levels, 'Boards')
  assert.ok(EXAMPLES['c64-puzzle'])
})
