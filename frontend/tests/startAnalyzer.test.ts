import assert from 'node:assert/strict'
import test from 'node:test'
import { analyze } from '../src/services/startAnalyzer.ts'
import type { InputProfileInfo, ScreenSample } from '../src/services/startAnalyzer.ts'

/** A platform game's screen: its blocks read as words, and nobody changed the C64's own interrupt address. */
const screen: ScreenSample = {
  at: 1, n: 1, mode: 'text', rows: [], staticText: 'SCORE KEYS TIME / THE WAY DOWN / ABE ABE CAB / FADE BEAD CAGE', scrollText: '', movingRows: 0,
  basicBanner: false, lastLine: '', kernalIrq: true, ports: { dc00Reads: 1, dc01Reads: 1, dc00Writes: 2 },
}
const profile = (joystickOnly: boolean): InputProfileInfo => ({
  sha256: null, startupSequence: [], startupSource: null, joystickPort: null, joystickPortSource: null, controls: {}, joystickOnly,
})
const keys = (p: InputProfileInfo | null, s = screen) => analyze(s, null, p, { gameplay: false, nextStep: 0, basicSince: 0, elapsed: 30 }).keymap

test('games of the Game Studio always get the joystick', () => {
  assert.deepEqual(keys(profile(false)), { arrows: 'cursor', space: 'space' }) // what went wrong: taken for a text adventure
  assert.deepEqual(keys(profile(true)), { arrows: 'joy', space: 'fire' })
  assert.deepEqual(keys(profile(true), { ...screen, basicBanner: true, lastLine: 'READY.' }), { arrows: 'joy', space: 'fire' })
  assert.deepEqual(keys(null), { arrows: 'cursor', space: 'space' }) // other games as before
})
