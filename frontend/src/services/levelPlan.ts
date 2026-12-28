/** Levels made by hand: the same places and limits as in backend/app/gamestudio (spec.py and the engine's _course). */
export const KINDS = ['drifter', 'weaver', 'hunter', 'bruiser'] as const
export type Kind = (typeof KINDS)[number]
export type Formation = 'scattered' | 'left' | 'middle' | 'right' | 'stairs-right' | 'stairs-left' | 'sides' | 'row'
/** Times are in pictures, 50 in a second. */
export interface Wave { enemies: Kind[]; count: number; formation: Formation; gap: number; pause: number; wait: boolean }
export interface Level { speed: number; fire: number; boss: boolean; waves: Wave[] }

export const MAX_LEVELS = 20
export const MAX_WAVES = 12
export const ROW = 6
export const FORMATIONS: [Formation, string][] = [
  ['scattered', 'Scattered'], ['row', 'Row, all at once'], ['left', 'Column on the left'], ['middle', 'Column in the middle'], ['right', 'Column on the right'],
  ['stairs-right', 'Stairs to the right'], ['stairs-left', 'Stairs to the left'], ['sides', 'From both sides'],
]
const [d, w, h, b] = KINDS
const MIXES: [Kind[], string][] = [
  [[d], 'Drifters'], [[w], 'Weavers'], [[h], 'Hunters'], [[b], 'Bruisers'], [[d, w, h, b], 'All four kinds'], [[d, d, d, w], 'Mostly drifters, some weavers'],
  [[d, d, w, h], 'Drifters, weavers, hunters'], [[d, w, w, h], 'Mostly weavers'], [[w, h, h, b], 'Mostly hunters'], [[w, h, b, b], 'Mostly bruisers'],
]
const key = (kinds: Kind[]) => kinds.join('+')

/** The choices for a wave. Its own mix is added if a design has one that is not in the list. */
export function mixes(now: Kind[]): [string, string][] {
  const list = MIXES.map(([k, label]) => [key(k), label] as [string, string])
  return list.some(([k]) => k === key(now)) ? list : [...list, [key(now), now.join(', ')]]
}
export const mixKey = key
export const mixOf = (text: string) => text.split('+') as Kind[]

/** Where the enemies of a wave start, from 0 (left) to 1 (right). Scattered ones really differ each time; here they only look so. */
export function places(wave: Wave): number[] {
  const [lo, hi] = wave.enemies.includes('weaver') ? [54, 117] : [22, 149]
  const mid = Math.floor((lo + hi) / 2), wide = Math.floor((hi - lo) / 5)
  const start = { scattered: mid, left: lo, middle: mid, right: hi, 'stairs-right': lo, 'stairs-left': hi, sides: lo, row: mid - Math.floor(wide * (wave.count - 1) / 2) }
  let x = start[wave.formation]
  let step = { scattered: 0, left: 0, middle: 0, right: 0, 'stairs-right': wide, 'stairs-left': -wide, sides: hi - lo, row: wide }[wave.formation]
  return Array.from({ length: wave.count }, (_, i) => {
    const at = wave.formation === 'scattered' ? lo + (i * 61 + 17) % (hi - lo) : x
    if (x + step > hi || x + step < lo) step = -step
    x += step
    return (at - 12) / 148
  })
}

/** Seconds in which new enemies come, at normal difficulty. */
export const seconds = (level: Level) =>
  level.waves.reduce((sum, v) => sum + v.pause + (v.formation === 'row' ? 0 : v.gap * (v.count - 1)), 0) / 50

export const enemies = (level: Level) => level.waves.reduce((sum, v) => sum + v.count, 0)

/** A new wave, or an old one with other values that keeps the limit of a row. */
export function wave(change: Partial<Wave> = {}, from?: Wave): Wave {
  const v: Wave = { ...(from ?? { enemies: ['drifter'], count: 6, formation: 'scattered', gap: 35, pause: 50, wait: false }), ...change }
  return v.formation === 'row' && v.count > ROW ? { ...v, count: ROW } : v
}

/** Moves one entry of a list by one place. */
export function moved<T>(list: T[], i: number, by: -1 | 1): T[] {
  const out = [...list], j = i + by
  if (j < 0 || j >= out.length) return list
  ;[out[i], out[j]] = [out[j], out[i]]
  return out
}
