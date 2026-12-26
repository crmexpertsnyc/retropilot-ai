import assert from 'node:assert/strict'
import test from 'node:test'
import { playNotes } from '../src/services/playTargets.ts'

const t = (id: string, ready: 'yes' | 'setup' | 'no', message = '', runs = true) => ({ id, name: id, runs, ready, message })

test('nothing is said while the C64 is ready', () => {
  assert.deepEqual(playNotes(null), [])
  assert.deepEqual(playNotes({ best: 'c64u', targets: [t('c64u', 'yes'), t('browser-c64', 'setup', 'one download')] }), [])
})

test('a C64 that is off is explained, and the browser is offered only when it can play the game', () => {
  const off = t('c64u', 'no', 'It is off.')
  assert.deepEqual(playNotes({ best: 'browser-c64', targets: [off, t('browser-c64', 'yes')] }), ['📺 It is off. Play in browser works without it.'])
  assert.deepEqual(playNotes({ best: null, targets: [off, t('browser-c64', 'no', 'No SID files.', false)] }), ['📺 It is off.'])
})

test('an Amiga game is not told twice to use the browser', () => {
  const notes = playNotes({ best: 'browser-amiga', targets: [t('c64u', 'no', "A C64 can't run it. Use Play in browser.", false), t('browser-amiga', 'yes')] })
  assert.deepEqual(notes, ["📺 A C64 can't run it. Use Play in browser."])
})
