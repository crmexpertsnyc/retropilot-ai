import assert from 'node:assert/strict'
import test from 'node:test'
import { addedText } from '../src/services/tidyAdded.ts'

const job = (added: string[], failed = 0, stopped = false) => ({
  running: false, done: 0, total: 0, stopped,
  added: added.map((title, id) => ({ id, title, gameId: id })), failed: Array.from({ length: failed }, (_, id) => ({ id, title: 'x', why: 'y' })),
})

test('the end of adding is said truthfully', () => {
  assert.equal(addedText(job(['Rogue'])), 'Rogue is in your library.')
  assert.equal(addedText(job(['a', 'b'], 1)), '2 games added to your library. 1 game could not be added.')
  assert.equal(addedText(job([], 2)), 'Nothing was added. 2 games could not be added.')
  assert.equal(addedText(job(['a', 'b'], 0, true)), '2 games added to your library. You stopped it before the end.')
})
