/** Draws a room as the C64 shows it. The same rules as backend/app/gamestudio/engines/adventure/art.py: a block is 8 by 16 double dots, 1 and 2 are
 *  the two colors of the room, 3 is the block's own color, which can be another one in each quarter. */
import type { Look, Own, Room, Step, World } from './adventure'

export interface Kit {
  blocks: Record<string, { color: number; rows: string[] }>; stamps: { id: string; kind: string; size: Step; rows: string[] }[]; people: Record<string, string[]>
}
export interface Pic { colors: number[]; rows: string[] }
export interface Stamp { id: string; kind: string; size: Step; rows: string[]; name: string }
export interface Pictures { blocks: Record<string, Pic>; stamps: Stamp[] }
const SEE_THROUGH = ['thing', 'hanging']

export const blocksOf = (o: Own): string[] => Array.from({ length: o.size[0] * o.size[1] }, (_, i) => String.fromCharCode(o.letter.charCodeAt(0) + i))
export function pictures(kit: Kit, own: Own[]): Pictures {
  const blocks: Record<string, Pic> = Object.fromEntries(Object.entries(kit.blocks).map(([k, b]) => [k, { colors: [b.color, b.color, b.color, b.color], rows: b.rows }]))
  const stamps: Stamp[] = kit.stamps.map((s) => ({ ...s, name: s.id.charAt(0).toUpperCase() + s.id.slice(1) }))
  for (const o of own) {
    const [w, h] = o.size, dots = o.dots.split('/'), letters = blocksOf(o)
    letters.forEach((l, i) => {
      const x = i % w, y = Math.floor(i / w)
      blocks[l] = {
        colors: [0, 1].flatMap((b) => [0, 1].map((a) => Number(o.colors[(y * 2 + b) * w * 2 + x * 2 + a]))), rows: dots.slice(y * 16, y * 16 + 16).map((r) => r.slice(x * 8, x * 8 + 8)),
      }
    })
    stamps.push({ id: o.id, name: o.name, kind: o.clear ? 'thing' : 'own', size: o.size, rows: Array.from({ length: h }, (_, y) => letters.slice(y * w, y * w + w).join('')) })
  }
  return { blocks, stamps }
}
/** A small thing on the block it lies on: where the thing has no dot, the block shows. */
export function over(a: Pic, b: Pic): Pic {
  const out = a.rows.map((r) => r.split('')), colors: number[] = []
  for (let q = 0; q < 4; q++) {
    const top = q >> 1, left = q & 1, cells = Array.from({ length: 32 }, (_, i) => [top * 8 + (i >> 2), left * 4 + (i & 3)])
    const used = cells.some(([y, x]) => a.rows[y][x] === '3')
    colors.push(used ? a.colors[q] : b.colors[q])
    for (const [y, x] of cells) if (a.rows[y][x] === '.') { const d = b.rows[y][x]; out[y][x] = d === '3' && used && a.colors[q] !== b.colors[q] ? '2' : d }
  }
  return { colors, rows: out.map((r) => r.join('')) }
}
export function stampAt(p: Pictures, room: Room, art: string, at: Step): [number, Pic][] {
  const s = p.stamps.find((x) => x.id === art), out: [number, Pic][] = []
  s?.rows.forEach((row, y) => [...row].forEach((letter, x) => {
    const bx = at[0] + x, by = at[1] + y
    if (bx < 0 || by < 0 || bx > 19 || by > 7) return
    const below = p.blocks[room.blocks[by][bx]] ?? p.blocks[' ']
    out.push([by * 20 + bx, SEE_THROUGH.includes(s.kind) ? over(p.blocks[letter], below) : p.blocks[letter]])
  }))
  return out
}
/** The 160 blocks of a room. ``states``: things to show in another state than the first one. */
export function roomBlocks(p: Pictures, w: World, room: Room, states: Record<string, string> = {}): Pic[] {
  const out = room.blocks.flatMap((line) => [...line].map((b) => p.blocks[b] ?? p.blocks[' ']))
  const lay = (art: string, at: Step) => { for (const [n, pic] of stampAt(p, room, art, at)) out[n] = pic }
  for (const d of room.decor) lay(d.art, d.at)
  for (const o of room.objects) { const art = o.states[states[o.id] ?? o.state]; if (art) lay(art, o.at) }
  for (const i of w.items) if (i.room === room.id && !i.carried && states[i.id] !== 'gone') lay(i.art, i.at)
  return out
}
export type Pen = Pick<CanvasRenderingContext2D, 'fillStyle' | 'fillRect'>
/** Draws one block at a place in dots. ``size``: canvas dots for one C64 dot in high resolution. */
export function drawPic(pen: Pen, pic: Pic, x: number, y: number, two: Step, palette: string[], size = 1) {
  pic.rows.forEach((row, r) => [...row].forEach((dot, d) => {
    if (dot === '.') return
    pen.fillStyle = palette[dot === '3' ? pic.colors[(r >> 3) * 2 + (d >> 2)] : two[Number(dot) - 1]]
    pen.fillRect((x + d * 2) * size, (y + r) * size, 2 * size, size)
  }))
}
/** Somebody standing on a step of the floor. ``view``: front, stand, step 1 or step 2. */
export function drawPerson(pen: Pen, kit: Kit, who: Look, at: Step, face: string, view: string, palette: string[], dark: number, skin: number, size = 1) {
  const front = face === 'front', x = at[0] * 16 - 4, y = at[1] * 8 - 2
  const parts: [string[], number][] = [[kit.people[`head ${who.hair} ${front ? 'front' : 'side'}`], who.top], [kit.people[`legs ${who.body} ${front ? 'front' : view}`], who.bottom]]
  parts.forEach(([rows, own], n) => rows?.forEach((row, r) => [...(face === 'left' ? [...row].reverse() : row)].forEach((dot, d) => {
    if (dot === '.') return
    pen.fillStyle = palette[dot === '1' ? dark : dot === '2' ? own : skin]
    pen.fillRect((x + d * 2) * size, (y + n * 21 + r) * size, 2 * size, size)
  })))
}

// ------------------------------------------------------------------ pictures of one's own
/** The first letter with enough free ones behind it. */
export function freeLetter(own: Own[], need: number): string {
  const used = new Set(own.flatMap(blocksOf).map((l) => l.charCodeAt(0)))
  for (let n = 0xE000; ; n++) if (Array.from({ length: need }, (_, i) => n + i).every((c) => !used.has(c))) return String.fromCharCode(n)
}
export function ownId(own: Own[], name: string): string {
  const stem = `own_${name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '').slice(0, 14) || 'picture'}`
  for (let n = 1; ; n++) { const id = n === 1 ? stem : `${stem}_${n}`; if (!own.some((o) => o.id === id)) return id }
}
export const emptyOwn = (own: Own[], name: string, size: Step): Own => ({
  id: ownId(own, name), name, letter: freeLetter(own, size[0] * size[1]), size, clear: true, colors: '1'.repeat(size[0] * size[1] * 4), dots: Array(size[1] * 16).fill('.'.repeat(size[0] * 8)).join('/'),
})
/** A picture of the studio as the beginning of one's own. */
export function ownFrom(p: Pictures, own: Own[], art: string): Own {
  const s = p.stamps.find((x) => x.id === art)!
  const o = emptyOwn(own, s.name.slice(0, 24), s.size), rows: string[] = [], colors: string[] = []
  for (const line of s.rows) {
    const pics = Array.from({ length: s.size[0] }, (_, x) => p.blocks[line[x]] ?? p.blocks[' '])
    for (let r = 0; r < 16; r++) rows.push(pics.map((b) => b.rows[r]).join(''))
    for (const half of [0, 2]) colors.push(pics.map((b) => `${b.colors[half]}${b.colors[half + 1]}`).join(''))
  }
  return { ...o, clear: SEE_THROUGH.includes(s.kind), dots: rows.join('/'), colors: colors.join('') }
}
const parts = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))
/** A picture from a file: every quarter block gets the own color that fits best beside black and the two colors of the room.
 *  ``pixels``: red, green, blue and opacity for each double dot. */
export function convert(pixels: Uint8ClampedArray, size: Step, two: Step, palette: string[]): Pick<Own, 'dots' | 'colors' | 'clear'> {
  const wide = size[0] * 8, high = size[1] * 16, colors: string[] = [], rgb = palette.map(parts)
  const out = Array.from({ length: high }, () => Array<string>(wide).fill('.'))
  const far = (i: number, c: number) => rgb[c].reduce((sum, v, k) => sum + [3, 6, 1][k] * (v - pixels[i + k]) ** 2, 0)
  let clear = false
  for (let q = 0; q < size[0] * size[1] * 4; q++) {
    const left = q % (wide / 4) * 4, top = Math.floor(q / (wide / 4)) * 8
    const cells = Array.from({ length: 32 }, (_, i): [number, number] => [left + (i & 3), top + (i >> 2)])
    let best = 0, least = Infinity, dots: string[] = []
    for (let own = 0; own < 8; own++) {
      let sum = 0
      const now = cells.map(([x, y]) => {
        const i = (y * wide + x) * 4
        if (pixels[i + 3] < 128) return '.'
        const each = [far(i, 0), far(i, two[0]), far(i, two[1]), far(i, own)], n = each.indexOf(Math.min(...each))
        sum += each[n]
        return '.123'[n]
      })
      if (sum < least) { least = sum; best = own; dots = now }
    }
    colors.push(String(best))
    cells.forEach(([x, y], i) => { out[y][x] = dots[i]; if (pixels[(y * wide + x) * 4 + 3] < 128) clear = true })
  }
  return { dots: out.map((r) => r.join('')).join('/'), colors: colors.join(''), clear }
}
