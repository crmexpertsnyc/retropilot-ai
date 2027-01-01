import assert from 'node:assert/strict'
import { test } from 'node:test'
import { reachable } from '../src/services/streamNotice.ts'

const desk = { name: 'desk', url: 'http://192.0.2.20:8064' }
const same = { name: 'app', url: 'http://127.0.0.1:8074' }

test('a copy on the console\'s own computer is only offered to a browser on that computer', () => {
  assert.deepEqual(reachable([desk, same], 'localhost'), [desk, same])
  assert.deepEqual(reachable([desk, same], '192.0.2.5'), [desk])
  assert.deepEqual(reachable([{ name: 'x', url: 'nonsense' }], '192.0.2.5'), [])
})
