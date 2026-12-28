// Takes the C64's original system ROMs out of EmulatorJS's VICE core, so that the web pages do not hand them out.
// The core keeps empty places; the player fills them at the start (see copy-emulator.mjs): with the free Open ROMs, or
// with ROM files of the console's owner. Anything unexpected is an error: a core that may still hold ROMs is not used.
import { readFileSync } from 'node:fs'
import vm from 'node:vm'
import { deflateRawSync } from 'node:zlib'

const ROMS = 22 // in core-vice_x64sc 4.2.3: 5 KERNALs, BASIC, 2 character sets, 14 drives
const KIND = [[/^basic-/, 'basic'], [/^kernal-/, 'kernal'], [/^chargen-/, 'chargen'], [/^dos1541/, 'dos1541'],
  [/^dos1571-/, 'dos1571'], [/^dos1581-/, 'dos1581']]

/** Files in a .7z, read with EmulatorJS's own extractor (a script for a web worker). */
export function un7z(data, extractor) {
  const files = {}
  const world = { postMessage: (m) => { if (m.t === 2) files[m.file] = Buffer.from(m.data) }, importScripts() {}, close() {},
    console: { log() {}, warn() {}, error() {} }, setTimeout, clearTimeout, location: { href: '' } }
  world.self = world
  vm.createContext(world)
  vm.runInContext(readFileSync(extractor, 'utf8'), world)
  world.input = data
  vm.runInContext('onmessage({ data: new Uint8Array(input) })', world)
  return files
}

const CRC = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0 })
const crc32 = (b) => { let c = 0xffffffff; for (const x of b) c = CRC[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0 }

/** A .zip with these files (the player reads .zip as well as .7z). */
export function zip(files) {
  const parts = [], central = []
  let at = 0
  for (const [name, data] of Object.entries(files)) {
    const n = Buffer.from(name), packed = deflateRawSync(data, { level: 9 }), h = Buffer.alloc(30)
    h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(20, 4); h.writeUInt16LE(8, 8); h.writeUInt16LE(0x21, 12) // 1 Jan 1980
    h.writeUInt32LE(crc32(data), 14); h.writeUInt32LE(packed.length, 18); h.writeUInt32LE(data.length, 22); h.writeUInt16LE(n.length, 26)
    const c = Buffer.alloc(46)
    c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(20, 4); h.copy(c, 6, 4, 30); c.writeUInt32LE(at, 42)
    parts.push(h, n, packed); central.push(c, n)
    at += 30 + n.length + packed.length
  }
  const dir = Buffer.concat(central), end = Buffer.alloc(22), count = Object.keys(files).length
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(count, 8); end.writeUInt16LE(count, 10)
  end.writeUInt32LE(dir.length, 12); end.writeUInt32LE(at, 16)
  return Buffer.concat([...parts, dir, end])
}

/** Where the WebAssembly file's data goes in memory: [address, offset in the file, length]. */
function segments(wasm) {
  const out = []
  let p = 8
  const num = (signed = false) => {
    let r = 0, s = 0, b
    do { b = wasm[p++]; r += (b & 127) * 2 ** s; s += 7 } while (b & 128)
    return signed && b & 64 ? r - 2 ** s : r
  }
  while (p < wasm.length) {
    const id = wasm[p++], size = num(), end = p + size
    if (id === 11) {
      for (let n = num(); n > 0; n--) {
        if (num() !== 0 || wasm[p++] !== 0x41) throw new Error('data with an unknown layout')
        const at = num(true)
        p++ // end of the address
        const len = num()
        out.push([at, p, len])
        p += len
      }
    }
    p = end
  }
  return out
}

/** Empties all ROMs. Gives { wasm, places: { kind: [[address, size], …] } }. */
export function stripRoms(original) {
  const wasm = Buffer.from(original), segs = segments(wasm)
  const each = (at, size, use) => {
    let got = 0
    for (const [a, o, l] of segs) {
      const from = Math.max(a, at), to = Math.min(a + l, at + size)
      if (from < to) { use(o + from - a, o + to - a); got += to - from }
    }
    return got
  }
  // VICE's table of ROMs: address of the file name, least size, most size, size, address of the ROM
  const names = new Map(), text = original.toString('latin1')
  for (const m of text.matchAll(/(?:basic|kernal|chargen|dos\d+\w*)-[\w+.-]+\.bin\0/g)) {
    const seg = segs.find(([, o, l]) => o <= m.index && m.index < o + l)
    if (seg) names.set(seg[0] + m.index - seg[1], m[0].slice(0, -1))
  }
  const found = new Map(), places = {}
  for (let i = 0; i + 20 <= original.length; i++) {
    const name = names.get(original.readUInt32LE(i))
    if (!name) continue
    const [least, most, size, at] = [4, 8, 12, 16].map((n) => original.readUInt32LE(i + n))
    if (least < 0x1000 || least > size || size > most || most > 0x8000 || size % 0x1000 || found.has(name)) continue
    if (each(at, size, () => {}) === 0) continue
    each(at, size, (from, to) => wasm.fill(0, from, to))
    found.set(name, at)
    const kind = KIND.find(([re]) => re.test(name))?.[1]
    if (kind) (places[kind] ||= []).push([at, size])
  }
  const left = ['CBMBASIC', 'COMMODORE 64 BASIC', 'CBM DOS'].filter((t) => wasm.includes(t))
  if (found.size !== ROMS || left.length) {
    throw new Error(`found ${found.size} of ${ROMS} ROMs in the VICE core${left.length ? `, still there: ${left}` : ''}. `
      + 'The core has changed: check scripts/c64-roms.mjs before these pages are built.')
  }
  return { wasm, places }
}
