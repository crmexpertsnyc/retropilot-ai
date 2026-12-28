import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import test from 'node:test'
import { inflateRawSync } from 'node:zlib'
import { stripRoms, un7z, zip } from '../scripts/c64-roms.mjs'

const modules = join(import.meta.dirname, '../node_modules/@emulatorjs')
const extractor = join(modules, 'emulatorjs/data/compression/extract7z.js')

for (const core of ['vice_x64sc-wasm.data', 'vice_x64sc-legacy-wasm.data']) {
  test(`${core}: every original ROM is taken out, and nothing else`, () => {
    const before = un7z(readFileSync(join(modules, 'core-vice_x64sc', core)), extractor)['vice_x64sc_libretro.wasm']
    const { wasm, places } = stripRoms(before)
    assert.equal(wasm.length, before.length)
    for (const text of ['CBMBASIC', 'CBM DOS']) assert.ok(before.includes(text) && !wasm.includes(text), text)
    let changed = 0
    for (let i = 0; i < wasm.length; i++) if (wasm[i] !== before[i]) { changed++; assert.equal(wasm[i], 0) }
    assert.ok(changed > 200_000 && changed < 330_000, String(changed))
    assert.deepEqual(Object.fromEntries(Object.entries(places).map(([k, v]) => [k, v.length])).kernal, 5)
    assert.ok(WebAssembly.validate(wasm))
    assert.throws(() => stripRoms(wasm.subarray(0, 8)), /0 of 22/) // a core we do not know is refused
  })
}

test('zip: what goes in comes out', () => {
  const z = zip({ 'a.txt': Buffer.from('hello hello hello') })
  assert.equal(inflateRawSync(z.subarray(35, 35 + z.readUInt32LE(18))).toString(), 'hello hello hello')
})
