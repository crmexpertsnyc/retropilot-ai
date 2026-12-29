import assert from 'node:assert/strict'
import { test } from 'node:test'
import { BASIC, FILES, HISTORY, INSIDE, KEYS, POKES, QUESTIONS, WORDS, questionOf, shuffled } from '../src/handbook/facts.ts'
import { OPENINGS, letterSize, pictureSize } from '../src/opening/draw.ts'
import { another, shouldOpen } from '../src/opening/when.ts'
import { CHOICES, PLAIN_LOOK, readLook } from '../src/services/look.ts'
import { DRUMS, EXAMPLES, NOTES, STEPS, emptyTune, hertz, readTune, wav } from '../src/toys/music.ts'

const base = { opening: 'random', when: 'visit' as const, path: '/', seenThisVisit: false, lastDay: null, today: 'Mon' }
test('the opening plays once a visit, once a day or always, and never over a TV or a stream', () => {
  assert.ok(shouldOpen(base))
  assert.ok(!shouldOpen({ ...base, seenThisVisit: true }))
  assert.ok(!shouldOpen({ ...base, opening: 'off', when: 'always' }))
  assert.ok(!shouldOpen({ ...base, when: 'day', lastDay: 'Mon' }))
  assert.ok(shouldOpen({ ...base, when: 'day', lastDay: 'Sun', seenThisVisit: true }))
  assert.ok(shouldOpen({ ...base, when: 'always', seenThisVisit: true }))
  for (const path of ['/stream-view', '/desktop', '/tv', '/netplay/join', '/emulate/5']) assert.ok(!shouldOpen({ ...base, when: 'always', path }), path)
  assert.ok(shouldOpen({ ...base, path: '/library' }))
})
test('a different opening each time', () => {
  for (const c of [0, 0.3, 0.6, 0.999]) assert.notEqual(another(['a', 'b', 'c'], 'b', c), 'b')
  assert.equal(another(['a'], 'a', 0.5), 'a')
})
test('every opening can be chosen, and a stored choice comes back', () => {
  assert.deepEqual([...CHOICES.opening].sort(), ['off', 'random', ...OPENINGS.map((o) => o.id)].sort())
  const mine = { ...PLAIN_LOOK, opening: 'harbor', openingWhen: 'always', openingLength: 'long', openingSound: true, greeting: 'HELLO' }
  assert.deepEqual(readLook(JSON.stringify(mine)), mine)
  const odd = readLook('{"opening":"x","openingSound":"yes","greeting":7}')
  assert.deepEqual([odd.opening, odd.openingSound, odd.greeting], ['random', false, ''])
  assert.equal(readLook(JSON.stringify({ greeting: 'A'.repeat(99) })).greeting.length, 28)
})
test('the name fits on wide and narrow windows', () => {
  for (const [w, h] of [[1920, 1080], [390, 844], [844, 390], [320, 568], [3440, 1440]]) {
    const p = pictureSize(w, h)
    assert.ok(p.W >= 240 && p.W <= 640 && Math.abs(p.W / p.H - w / h) < 0.05)
    assert.ok('RETROPILOT AI'.length * letterSize('RETROPILOT AI', p.W) <= p.W)
  }
})
test('the handbook: no double entries; each question has four different answers and a stable order', () => {
  for (const part of [BASIC, FILES, HISTORY, INSIDE, KEYS, POKES, WORDS]) { assert.equal(new Set(part.map((r) => r.name)).size, part.length); for (const r of part) assert.ok(r.text) }
  const places = new Set<number>()
  QUESTIONS.forEach((q, i) => {
    assert.equal(new Set(q.answers).size, 4, q.ask)
    assert.deepEqual([...shuffled(q, i)].sort(), [...q.answers].sort())
    assert.deepEqual(shuffled(q, i), shuffled(q, i))
    places.add(shuffled(q, i).indexOf(q.answers[0]))
  })
  assert.equal(places.size, 4)
  assert.equal(new Set(QUESTIONS.map((_, d) => questionOf(20000 + d))).size, QUESTIONS.length)
  for (let round = 0; round < 20; round++) assert.equal(new Set(Array.from({ length: 10 }, (_, i) => (round + i * 7) % QUESTIONS.length)).size, 10)
})
test('tunes: examples are whole, a kept one comes back, a broken one does not', () => {
  for (const { tune } of EXAMPLES) {
    assert.deepEqual(readTune(JSON.stringify(tune)), tune)
    assert.ok(tune.notes.length === NOTES.length && tune.drums.length === DRUMS.length && tune.bass.every((n) => [0, 1, 3, 5, 6, 8, 10, 13].includes(n)))
    assert.ok([...tune.notes, ...tune.drums].every((r) => r.length === STEPS))
  }
  assert.equal(readTune('{"notes":[]}'), null)
  assert.equal(readTune('nope'), null)
  assert.equal(readTune(JSON.stringify({ ...emptyTune(), bpm: 9999 }))!.bpm, 220)
  assert.equal(Math.round(hertz('A4')), 440)
  assert.equal(Math.round(hertz('C5')), 523)
})
test('the sound file has a right header', () => {
  const f = wav(new Float32Array([0, 1, -1]), 44100), v = new DataView(f.buffer)
  assert.equal(f.length, 50)
  assert.equal(String.fromCharCode(...f.slice(0, 4)), 'RIFF')
  assert.equal(v.getUint32(40, true), 6)
  assert.equal(v.getInt16(46, true), 32767)
})
