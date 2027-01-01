/** Mazes of a first-person shooter, one letter for each cell. What the letters mean is the same in the engine's model.py and engine.asm. */
export interface Maze { name: string; look: string; rows: string[] }

export const SIZE = 16, MAX_MAZES = 8, MOST_THINGS = 24
export const CELLS: [letter: string, label: string][] = [
  ['.', 'Nothing'], ['#', 'Wall'], ['2', 'Second wall'], ['3', 'Third wall'], ['4', 'Fourth wall'], ['+', 'Door'], ['R', 'Red door'], ['B', 'Blue door'], ['S', 'Hidden door'],
  ['E', 'Way out'], ['P', 'Start'], ['g', 'Sentry'], ['c', 'Crawler'], ['w', 'Warden'], ['K', 'Boss'], ['o', 'Crystal'], ['h', 'Health'], ['a', 'Charge'], ['H', 'Heavy blaster'], ['r', 'Red key'], ['b', 'Blue key'],
]
export const LOOKS: [string, string][] = [
  ['auto', 'One that fits the name'], ['vault', 'Vault'], ['cellar', 'Cellar'], ['station', 'Space station'], ['ruins', 'Ruins'], ['lab', 'Laboratory'],
]
/** What names make a maze look like, as in design.py. */
const NAMED: [string, RegExp][] = [
  ['vault', /\bvaults?\b|\bbanks?\b|\bbunkers?\b|\bserver\w*|\bdata\b/i],
  ['cellar', /\bcellars?\b|\bdungeons?\b|\bcaves?\b|\bbasements?\b|\bsewers?\b|\bcrypts?\b|\bmines?\b/i],
  ['station', /\bstations?\b|\bspace\w*|\borbit\w*|\bstarship\b|\bmoon\b|\bmars\b/i],
  ['ruins', /\bruins?\b|\btemples?\b|\bdeserts?\b|\bpyramids?\b|\bcastles?\b|\bancient\b/i],
  ['lab', /\blabs?\b|\blaborator\w+|\bfactor(?:y|ies)\b|\boffices?\b|\bhospitals?\b/i],
]
const ORDER = LOOKS.slice(1).map(([k]) => k)
export function lookOf(maze: Maze, n: number, game: string): string {
  if (maze.look !== 'auto') return maze.look
  const found = NAMED.map(([look, words]) => [words.exec(maze.name)?.index ?? 99, look] as const).filter(([i]) => i < 99).sort((a, b) => a[0] - b[0])
  return found[0]?.[1] ?? (game === 'auto' ? ORDER[n % ORDER.length] : game)
}

/** What stands in the way, in the order of the engine: free, four walls, door, red, blue, way out, hidden door. */
const SOLID = '.#234+RBES', THINGS = 'gcwoharbKH', CLOSED = '#234E'
export const solid = (letter: string) => Math.max(0, SOLID.indexOf(letter))
const isThing = (letter: string) => THINGS.includes(letter)

/** One cell changed. There is one start, and the outside stays closed. The same rows come back when nothing changes. */
export function withCell(rows: string[], x: number, y: number, letter: string): string[] {
  if (x < 0 || y < 0 || x >= SIZE || y >= SIZE || rows[y][x] === letter) return rows
  const edge = !x || !y || x === SIZE - 1 || y === SIZE - 1
  if (edge && !CLOSED.includes(letter)) return rows
  if (rows[y][x] === 'P') return rows // put the start somewhere else first
  if (isThing(letter) && !isThing(rows[y][x]) && [...rows.join('')].filter(isThing).length >= MOST_THINGS) return rows
  return rows.map((r, i) => {
    const now = 'PK'.includes(letter) ? r.replace(letter, '.') : r
    return i === y ? now.slice(0, x) + letter + now.slice(x + 1) : now
  })
}
export const plainMaze = (): string[] => Array.from({ length: SIZE }, (_, y) => y % (SIZE - 1) === 0 ? '#'.repeat(SIZE)
  : y === 7 ? `#P${'.'.repeat(SIZE - 3)}E` : `#${'.'.repeat(SIZE - 2)}#`)

const WAYS = [1, -1, SIZE, -SIZE]
/** Hidden doors as what they look like: the wall beside them. */
export const disguised = (cells: string) => cells.replace(/S/g, (_, i: number) => WAYS.map((d) => cells[i + d]).find((x) => x && '#234'.includes(x)) ?? '#')
const open = (x: string, keys: number, hidden = false) => !CLOSED.includes(x) && (x !== 'S' || hidden) && (x !== 'R' || !!(keys & 1)) && (x !== 'B' || !!(keys & 2))
const keyOf = (x: string) => x === 'r' ? 1 : x === 'b' ? 2 : 0

/** The cells of the shortest way out, keys picked up on the way; null: there is none. */
export function wayOut(cells: string): number[] | null {
  const start = cells.indexOf('P') * 4, before = new Map<number, number>([[start, -1]])
  for (const now of before.keys()) { // a Map goes on over what is added meanwhile
    const at = now >> 2, keys = now & 3
    for (const d of WAYS) {
      const to = at + d, x = cells[to]
      if (x === undefined || x !== 'E' && !open(x, keys)) continue
      const next = to * 4 + (keys | keyOf(x))
      if (before.has(next)) continue
      before.set(next, now)
      if (x !== 'E') continue
      const path = []
      for (let n = next; n !== start; n = before.get(n)!) path.push(n >> 2)
      return path.reverse()
    }
  }
  return null
}
function reached(cells: string, hidden = true): Set<number> {
  for (let keys = 0; ;) {
    const seen = new Set([cells.indexOf('P')])
    let more = keys
    for (const at of seen) for (const d of WAYS) {
      const x = cells[at + d]
      if (x === undefined || !open(x, keys, hidden)) continue
      seen.add(at + d)
      more |= keyOf(x)
    }
    if (more === keys) return seen
    keys = more
  }
}
export interface Look { wrong: string; bad: number[]; way: number[] }
const known = new WeakMap<string[], Look>()
/** Why a maze can't be built, in the words of model.py, the cells it is about, and the way out. */
export function look(rows: string[]): Look {
  const had = known.get(rows)
  if (had) return had
  const cells = rows.join(''), wrong: string[] = [], bad: number[] = []
  ;[...cells].forEach((x, i) => {
    const c = i % SIZE, r = Math.floor(i / SIZE)
    if ((!c || !r || c === SIZE - 1 || r === SIZE - 1) && !CLOSED.includes(x)) bad.push(i)
  })
  if (bad.length) wrong.push('the outside has to be closed: walls, or the way out')
  if (cells.split('P').length !== 2) wrong.push('it needs one start')
  if (!cells.includes('E')) wrong.push('it needs a way out')
  let way: number[] = []
  if (!wrong.length) {
    const found = wayOut(cells), seen = reached(cells)
    if (found) way = found
    else wrong.push([...seen].some((i) => WAYS.some((d) => cells[i + d] === 'E')) ? 'nobody may need a hidden door to get out' : 'the way out can’t be reached')
    const bosses = [...cells].flatMap((x, i) => x === 'K' ? [i] : [])
    if (bosses.length > 1) { bad.push(...bosses); wrong.push('it has room for one boss') }
    else if (bosses.length && seen.has(bosses[0]) && !reached(cells, false).has(bosses[0])) { bad.push(...bosses); wrong.push('nobody may need a hidden door to get to the boss') }
    ;[...cells].forEach((x, i) => {
      if (!isThing(x) || seen.has(i)) return
      bad.push(i)
      wrong.push(`row ${Math.floor(i / SIZE) + 1}, column ${i % SIZE + 1}: nobody can get to the ${CELLS.find(([l]) => l === x)![1].toLowerCase()}`)
    })
  }
  const text = wrong.slice(0, 3).join('; ') + (wrong.length > 3 ? `; and ${wrong.length - 3} more` : '')
  const made = { wrong: text && `${text[0].toUpperCase()}${text.slice(1)}.`, bad, way }
  known.set(rows, made)
  return made
}

// ---------------------------------------------------------------- seen from inside
/** What the engine gives the page: colors of each look (ceiling, floor, shade), of the walls, and eight lines for each wall pattern. */
export interface Inside { looks: Record<string, [number, number, number]>; walls: number[]; patterns: number[][]; focus: number; tall: number; man: number }
export interface Eye { x: number; y: number; turn: number }

/** Where the player stands at first, and looks along the longest free way. */
export function begin(rows: string[]): Eye {
  const cells = rows.join(''), start = cells.indexOf('P')
  const free = (d: number) => { let n = 0; for (let at = start + d; cells[at] !== undefined && !solid(cells[at]); at += d) n++; return n }
  const best = [1, SIZE, -1, -SIZE].map(free), turn = best.indexOf(Math.max(...best)) * Math.PI / 2
  return { x: start % SIZE + .5, y: Math.floor(start / SIZE) + .5, turn }
}
/** How far the wall is in this direction, what it is, and whether its side looks along x. */
export function ray(cells: string, { x, y }: Eye, turn: number): { far: number; wall: string; side: boolean } {
  const dx = Math.cos(turn) || 1e-9, dy = Math.sin(turn) || 1e-9, sx = Math.sign(dx), sy = Math.sign(dy)
  let cx = Math.floor(x), cy = Math.floor(y), ax = (cx + (dx > 0 ? 1 : 0) - x) / dx, ay = (cy + (dy > 0 ? 1 : 0) - y) / dy
  for (;;) {
    const side = ax < ay, far = side ? ax : ay
    if (side) { cx += sx; ax += Math.abs(1 / dx) } else { cy += sy; ay += Math.abs(1 / dy) }
    const wall = cx < 0 || cy < 0 || cx >= SIZE || cy >= SIZE ? '#' : cells[cy * SIZE + cx]
    if (solid(wall)) return { far, wall, side }
  }
}
/** A step ahead or back: along a wall when it is in the way. Doors open when somebody walks against them, keys are not asked for. */
export function walked(cells: string, eye: Eye, far: number): Eye {
  const clear = (x: number, y: number) => { const c = cells[Math.floor(y) * SIZE + Math.floor(x)]; return c !== undefined && (!solid(c) || '+RBS'.includes(c)) }
  const dx = Math.cos(eye.turn) * far, dy = Math.sin(eye.turn) * far, x = eye.x + dx, y = eye.y + dy, room = .3
  const to = { ...eye }
  if (clear(x + Math.sign(dx) * room, eye.y)) to.x = x
  if (clear(to.x, y + Math.sign(dy) * room)) to.y = y
  return to
}
