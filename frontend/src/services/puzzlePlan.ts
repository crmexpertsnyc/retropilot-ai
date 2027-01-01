/** Boards of a puzzle game, one letter for each cell. The rules are those of the engine's model.py and engine.asm: whoever changes one changes all three. */
export interface Board { name: string; look: string; hint: string; rows: string[] }

export const COLS = 20, ROWS = 11, MAX_BOARDS = 20, MOST_GEMS = 60, MOST_ENEMIES = 6, MOST_MOVES = 250, MOST_STATES = 200_000
export const CELLS: [letter: string, label: string][] = [
  ['.', 'Floor'], ['#', 'Wall'], [' ', 'Nothing'], ['P', 'Start'], ['E', 'Way out'], ['o', 'Gem'], ['i', 'Ice'], ['*', 'Gem on ice'],
  ['B', 'Crate'], ['T', 'Plate'], ['X', 'Crate on a plate'], ['b', 'Crate on ice'], ['O', 'Hole'], ['x', 'Cracked floor'], ['G', 'Gate'],
  ['^', 'Only up'], ['v', 'Only down'], ['<', 'Only left'], ['>', 'Only right'], ['@', 'Teleporter'],
  ['m', 'Enemy, right first'], ['M', 'Enemy, left first'], ['w', 'Enemy, down first'], ['W', 'Enemy, up first'],
]
export const LOOKS: [string, string][] = [
  ['auto', 'One that fits the name'], ['store', 'Storeroom'], ['frost', 'Frost'], ['garden', 'Garden'], ['ruins', 'Ruins'], ['station', 'Space station'],
]
const ORDER = LOOKS.slice(1).map(([k]) => k)
/** What names make a board look like, as in design.py. */
const NAMED: [string, RegExp][] = [
  ['frost', /\bsnow\w*|\bicy\b|\bice (?:cave|palace|world|castle|land)s?\b|\bfrozen\b|\bfrost\w*|\bwinter\b|\bglacier\b/i],
  ['garden', /\bgardens?\b|\bhedges?\b|\bwoods?\b|\bforests?\b|\bjungle\b|\bparks?\b|\bmeadows?\b/i],
  ['ruins', /\bruins?\b|\btemples?\b|\bpyramids?\b|\bdeserts?\b|\btombs?\b|\bcastles?\b|\bancient\b/i],
  ['station', /\bspace\b|\bstations?\b|\bspaceships?\b|\brockets?\b|\bmoon\b|\borbit\b|\blabs?\b|\blaborator(?:y|ies)\b/i],
  ['store', /\bwarehouses?\b|\bstore(?:s|rooms?|houses?)?\b|\bfactor(?:y|ies)\b|\bcellars?\b|\bbasements?\b|\bdepots?\b/i],
]
export function lookOf(board: Board, n: number, game: string): string {
  if (board.look !== 'auto') return board.look
  const found = NAMED.map(([look, words]) => [words.exec(board.name)?.index ?? 99, look] as const).filter(([i]) => i < 99).sort((a, b) => a[0] - b[0])
  return found[0]?.[1] ?? (game === 'auto' ? ORDER[n % ORDER.length] : game)
}

const count = (rows: string[], letters: string) => [...rows.join('')].filter((c) => letters.includes(c)).length
const put = (rows: string[], x: number, y: number, letter: string) => rows.map((r, i) => i === y ? r.slice(0, x) + letter + r.slice(x + 1) : r)

/** A letter at a place. There is one start and one way out, so drawing them moves them, and they can't be painted over. The edge takes only walls. */
export function withCell(rows: string[], x: number, y: number, letter: string): string[] {
  const now = rows[y]?.[x]
  if (now === undefined || now === letter || now === 'P' || now === 'E') return rows
  if ((x === 0 || y === 0 || x === COLS - 1 || y === ROWS - 1) && letter !== '#' && letter !== ' ') return rows
  return put('PE'.includes(letter) ? rows.map((r) => r.replaceAll(letter, '.')) : rows, x, y, letter)
}
export const plainBoard = (): string[] => Array.from({ length: ROWS }, (_, y) => y === 0 || y === ROWS - 1 ? '#'.repeat(COLS) : y === 5 ? '#.P..............E.#' : `#${'.'.repeat(COLS - 2)}#`)

/** What is wrong without looking for a way out. */
export function mistake(b: Board): string {
  if (count(b.rows, 'o*') > MOST_GEMS) return `A board has at most ${MOST_GEMS} gems.`
  if (![0, 2].includes(count(b.rows, '@'))) return 'A board has two teleporters or none.'
  if (count(b.rows, 'WwMm') > MOST_ENEMIES) return `A board has at most ${MOST_ENEMIES} enemies.`
  return ''
}
const some = (n: number, word: string) => `${n || 'no'} ${word}${n === 1 ? '' : 's'}`
const foes = (b: Board) => count(b.rows, 'WwMm')
export const summary = (b: Board) => [some(count(b.rows, 'o*'), 'gem'), some(count(b.rows, 'BbX'), 'crate'), some(count(b.rows, 'TX'), 'plate'), ...(foes(b) ? [foes(b) === 1 ? '1 enemy' : `${foes(b)} enemies`] : [])].join(', ').replace(/^n/, 'N')

// ---------------------------------------------------------------- the rules
const KIND: Record<string, number> = { '.': 0, '#': 1, i: 2, T: 3, O: 4, x: 5, G: 6, E: 7, '^': 8, v: 9, '<': 10, '>': 11, o: 12, '*': 13, ' ': 14, P: 0, B: 128, b: 130, X: 131, '@': 15, W: 16, w: 17, M: 18, m: 19 }
const LETTER: Record<number, string> = Object.fromEntries(Object.entries(KIND).filter(([l]) => l !== 'P').map(([l, k]) => [k, l]))
const FLOOR = 0, ICE = 2, PLATE = 3, HOLE = 4, CRACK = 5, GATE = 6, EXIT = 7, ARROWS = 8, GEM = 12, ICEGEM = 13, PAD = 15, ENEMY = 16, CRATE = 128
const STEP = [-COLS, COLS, -1, 1]
/** The board while it is played: what lies in each cell, 128 more with a crate on it, and where the player stands. */
export interface Position { cells: Uint8Array; at: number }

export const positionOf = (rows: string[]): Position => ({ cells: Uint8Array.from(rows.join(''), (c) => KIND[c]), at: rows.join('').indexOf('P') })
/** The same as letters, to draw it. The player is not in it. */
export const rowsOf = (p: Position): string[] => Array.from({ length: ROWS }, (_, y) => Array.from(p.cells.subarray(y * COLS, y * COLS + COLS), (k) => LETTER[k]).join(''))

const carries = (k: number) => k === FLOOR || k === ICE || k === PLATE || k === HOLE
function walks(cells: Uint8Array, to: number, way: number): boolean {
  const k = cells[to]
  if (k === FLOOR || k === ICE) return true
  if (k === 1 || k === 14 || k === HOLE || k >= ENEMY) return false
  if (k === GATE) return !cells.includes(PLATE)
  return k < ARROWS || k >= GEM || k - ARROWS === way
}
/** One push of the joystick (0 up, 1 down, 2 left, 3 right), after everything has come to rest. null: nothing moved, or an enemy got the player and
 *  the game took the move back. */
export function turn(p: Position, way: number): Position | null {
  const now = go(p, way)
  return now && !solvedAt(now) && now.cells.some(isEnemy) ? patrol(now) : now
}
const isEnemy = (k: number) => k >= ENEMY && k < ENEMY + 4
/** Every enemy goes one cell on, over floor only, or turns round and goes the other way. null: one of them got the player. */
function patrol({ cells, at }: Position): Position | null {
  const now = cells.slice()
  for (const [i, k] of cells.entries()) {
    if (!isEnemy(k)) continue
    const way = [k - ENEMY, (k - ENEMY) ^ 1].find((w) => now[i + STEP[w]] === FLOOR)
    if (way === undefined) continue
    now[i] = FLOOR
    now[i + STEP[way]] = ENEMY + way
    if (i + STEP[way] === at) return null
  }
  return { cells: now, at }
}
function go({ cells, at }: Position, way: number): Position | null {
  const d = STEP[way], to = at + d
  let now: Uint8Array
  if (cells[to] >= CRATE) {
    let c = to + d
    if (!carries(cells[c])) return null
    now = cells.slice()
    now[to] -= CRATE
    while (now[c] === ICE && carries(now[c + d])) c += d
    if (now[c] === HOLE) now[c] = FLOOR
    else now[c] += CRATE
  } else if (walks(cells, to, way)) now = cells.slice()
  else return null
  if (now[at] === CRACK) now[at] = HOLE
  for (;;) {
    at += d
    if (now[at] === GEM) now[at] = FLOOR
    else if (now[at] === ICEGEM) now[at] = ICE
    else if (now[at] === PAD) return { cells: now, at: now.findIndex((k, i) => k === PAD && i !== at) }
    if (now[at] !== ICE || !walks(now, at + d, way)) return { cells: now, at }
  }
}
export const solvedAt = (p: Position) => p.cells[p.at] === EXIT && ![PLATE, GEM, ICEGEM].some((k) => p.cells.includes(k))

/** `sure`: it is the shortest way, or there is none. */
export interface Found { moves: number[] | null; sure: boolean }
type Search = { go: (n: number) => Found | null }
const key = (p: Position) => String.fromCharCode(p.at, ...p.cells)
const left = (p: Position) => p.cells.reduce((n, k) => n + (k === PLATE || k === GEM || k === ICEGEM ? 1 : 0), 0)

/** Looks through positions, a part at a time. With `greedy` it goes on where the least is left to do: that finds some way, not the shortest. */
function looking(rows: string[], most: number, greedy: boolean): Search {
  type Step = { p: Position; from: Step | null; way: number }
  const first = positionOf(rows), came = new Set([key(first)])
  const todo: { steps: Step[]; next: number }[] = []
  const rank = (p: Position) => greedy ? left(p) : 0
  const add = (s: Step) => (todo[rank(s.p)] ??= { steps: [], next: 0 }).steps.push(s)
  add({ p: first, from: null, way: -1 })
  let end: Found | null = null
  return {
    go(n) {
      for (; !end && n > 0; n--) {
        const list = todo.find((l) => l && l.next < l.steps.length)
        if (!list) return end = { moves: null, sure: true }
        const here = list.steps[list.next++]
        for (let way = 0; way < 4; way++) {
          const p = turn(here.p, way)
          if (!p) continue
          const k = key(p)
          if (came.has(k)) continue
          came.add(k)
          const step = { p, from: here, way }
          if (solvedAt(p)) {
            const moves: number[] = []
            for (let s: Step | null = step; s?.from; s = s.from) moves.push(s.way)
            return end = { moves: moves.reverse(), sure: !greedy }
          }
          if (came.size >= most) return end = { moves: null, sure: false }
          add(step)
        }
      }
      return end
    },
  }
}
/** The shortest way out, or some way when there is too much to look at. `go(n)` looks at n more positions and gives null while it is not
 *  done, so a page can go on in between. */
export function search(rows: string[], most = MOST_STATES): Search {
  let now = looking(rows, most, false), second = false
  return {
    go(n) {
      const f = now.go(n)
      if (!f || f.sure || second) return f
      second = true
      now = looking(rows, most, true)
      return null
    },
  }
}
/** The same words as problem() in model.py. */
export function verdict(found: Found): string {
  if (!found.moves) return found.sure ? 'There is no way to all gems, a crate on every plate and the way out.' : `Too big to check: after ${MOST_STATES.toLocaleString('en')} positions there was still no way out. Use fewer crates or less room.`
  return found.moves.length > MOST_MOVES ? `It needs ${found.moves.length} moves. ${MOST_MOVES} are the most.` : ''
}
