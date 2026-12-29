import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { OPENINGS, RUN, drawOpening } from '../src/opening/draw.ts'
import type { OpeningId } from '../src/opening/draw.ts'
import { areaOf, drawScene, greetingAt, roomy, skyAt } from '../src/scene/scene.ts'
import type { Area } from '../src/scene/scene.ts'

/** A pen that only checks what it is given. */
const pen = () => {
  let n = 0
  const ok = (...v: number[]) => { n++; for (const x of v) assert.ok(Number.isFinite(x)) }
  const g = { set fillStyle(c: string) { assert.match(c, /^(#[0-9a-f]{6}|rgba?\()/) }, fillRect: ok, translate: ok, rect: ok, arc: ok, fillText: (_: string, x: number, y: number) => ok(x, y), beginPath() {}, fill() {}, clip() {}, save() {}, restore() {} }
  return { g: g as unknown as CanvasRenderingContext2D, count: () => n }
}
test('every landscape draws at any width and time, and stays light work', () => {
  for (const area of ['home', 'play', 'c64', 'discover', 'hobby'] as Area[]) for (const [w, h] of [[80, 26], [480, 76], [1200, 104]]) for (const sky of ['day', 'dusk', 'night'] as const) for (const s of [0, 3.7, 900]) {
    const p = pen()
    drawScene(p.g, area, w, h, s, sky)
    assert.ok(p.count() > 20 && p.count() < 60000, `${area} ${w}: ${p.count()}`)
  }
})
test('every opening draws from the first picture to the last', () => {
  for (const o of OPENINGS) for (const [W, H] of [[435, 272], [240, 519]]) for (let i = 0; i <= 20; i++) {
    const p = pen()
    drawOpening(o.id as OpeningId, { g: p.g, W, H, p: i / 20, s: i / 4, name: 'RETROPILOT AI', greeting: 'HELLO' })
    assert.ok(p.count() > 0, o.id)
  }
  for (const step of RUN) assert.ok(step.length === 12 && step.every((r) => r.length === 10))
})
test('the sky and the greeting follow the clock', () => {
  assert.deepEqual([3, 7, 12, 18, 23].map(skyAt), ['night', 'dusk', 'day', 'dusk', 'night'])
  assert.deepEqual([3, 9, 13, 21].map(greetingAt), ['Still up?', 'Good morning', 'Good afternoon', 'Good evening'])
})
test('every page of the menu has the colour of its group; full-height pages have no landscape', () => {
  const nav = readFileSync(new URL('../src/components/SideNav.tsx', import.meta.url), 'utf8')
  const icons = nav.slice(0, nav.indexOf('interface Item'))
  for (const id of ['play', 'c64', 'discover', 'hobby']) {
    const from = nav.indexOf(`{ id: '${id}', label`), part = nav.slice(from, nav.indexOf('\n  ] }', from))
    for (const [, path] of part.matchAll(/to: '([^']+)'/g)) { assert.equal(areaOf(path), id, path); assert.ok(icons.includes(`'${path}':`), path) }
  }
  assert.equal(areaOf('/'), 'home')
  assert.equal(areaOf('/games/7'), 'play')
  assert.ok(!roomy('/stream') && !roomy('/emulate/3') && roomy('/library') && roomy('/emulate'))
})
test('white can be read on the colour of each part (4.5 to 1)', () => {
  const css = readFileSync(new URL('../src/eightbit.css', import.meta.url), 'utf8')
  const found = [...css.matchAll(/--area: #([0-9a-f]{6})/g)]
  assert.equal(found.length, 5)
  for (const [, c] of found) {
    const [r, g, b] = [0, 2, 4].map((i) => parseInt(c.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    assert.ok(1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05) >= 4.5, c)
  }
})
