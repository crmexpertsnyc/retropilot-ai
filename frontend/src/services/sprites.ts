import type { Inside } from './mazePlan'
import type { Kit } from './roomPicture'
/** Pictures of a game as rows of dots: "." see-through, "1" and "3" colors that all pictures share, "2" the picture's own. */
export interface Picture { id: string; label: string; mirror: boolean; color: string; below?: string | null; rows: string[]; original: string[] }
export interface PaintColor { id: string; label: string; color: number; fixed?: boolean }
export interface Drawings {
  palette: string[]; shared: [string, string]; colors: PaintColor[]; pictures: Picture[]
  /** Only platform games, puzzles and races: the blocks of a level, 8 by 16 dots, and their colors. */
  tiles?: Record<string, string[]>; looks?: Record<string, { ground: number; one: number; two: number; own: number[] }>; things?: Record<string, number>
  /** What stands far behind some looks when a level scrolls: letters with tile and color, and 11 rows of 32 letters. */
  skylines?: Record<string, { tiles: Record<string, [string, number]>; rows: string[] }>
  /** Only adventures: what the room editor draws with. */
  kit?: Kit
  /** Only first-person shooters: how the engine shows a maze from inside. */
  maze?: Inside
}
export type Dot = '.' | '1' | '2' | '3'

export const COLOR_NAMES = ['black', 'white', 'red', 'cyan', 'purple', 'green', 'blue', 'yellow', 'orange', 'brown', 'light red', 'dark grey', 'grey', 'light green', 'light blue', 'light grey']

export function withDot(rows: string[], x: number, y: number, dot: Dot): string[] {
  if (!rows[y] || x < 0 || x >= rows[y].length || rows[y][x] === dot) return rows
  return rows.map((r, i) => i === y ? r.slice(0, x) + dot + r.slice(x + 1) : r)
}

/** All dots on the way from one place to the next: a fast finger leaves no gaps. */
export function line(x0: number, y0: number, x1: number, y1: number): [number, number][] {
  const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))
  return Array.from({ length: n + 1 }, (_, i) => [Math.round(x0 + (x1 - x0) * i / (n || 1)), Math.round(y0 + (y1 - y0) * i / (n || 1))])
}

/** The whole area of one color around a dot. */
export function filled(rows: string[], x: number, y: number, dot: string): string[] {
  const from = rows[y]?.[x]
  if (from === undefined || from === dot) return rows
  const out = rows.map((r) => r.split(''))
  const todo: [number, number][] = [[x, y]]
  while (todo.length) {
    const [a, b] = todo.pop()!
    if (out[b]?.[a] !== from) continue
    out[b][a] = dot
    todo.push([a + 1, b], [a - 1, b], [a, b + 1], [a, b - 1])
  }
  return out.map((r) => r.join(''))
}

export const flipped = (rows: string[]) => rows.map((r) => [...r].reverse().join(''))
export function moved(rows: string[], dx: number, dy: number): string[] {
  const empty = '.'.repeat(rows[0].length)
  const down = rows.map((_, y) => rows[y - dy] ?? empty)
  return down.map((r) => dx > 0 ? ('.'.repeat(dx) + r).slice(0, r.length) : (r + '.'.repeat(-dx)).slice(-dx))
}

/** What the design stores: only pictures and colors that differ from those of the engine. */
export const ownPictures = (pictures: Picture[]) =>
  Object.fromEntries(pictures.filter((p) => p.rows.join() !== p.original.join()).map((p) => [p.id, p.rows.join('/')]))
