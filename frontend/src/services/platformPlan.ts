/** Levels of a platform game: screens of 20 by 11 blocks, one letter for each. The rules are those of the engine's design.py. */
export interface PlatformLevel { name: string; theme: string; time: number; speed: number; boss_hits: number; rooms: string[][] }

export const COLS = 20, ROWS = 11, MAX_ROOMS = 5, MAX_PLATFORM_LEVELS = 12, MAX_FOES = 6, MAX_KEYS = 9, MAX_COINS = 99
export const BLOCKS: [letter: string, label: string][] = [
  ['.', 'Nothing'], ['#', 'Ground'], ['=', 'Platform'], ['^', 'Spikes'], ['o', 'Coin'], ['K', 'Key'], ['S', 'Spring'], ['L', 'Extra life'],
  ['P', 'Start'], ['E', 'Door'], ['w', 'Walker'], ['j', 'Jumper'], ['f', 'Flyer'], ['s', 'Spiky'],
  ['H', 'Ladder'], ['m', 'Moves sideways'], ['u', 'Lift, up and down'], ['B', 'Boss'],
]
export const LOOKS: [string, string][] = [
  ['auto', 'One that fits the name'], ['woods', 'Woods'], ['cave', 'Cave'], ['castle', 'Castle'], ['snow', 'Snow'], ['works', 'Machines'],
]
export const FOE: Record<string, string> = { w: 'walker0', j: 'jumper0', f: 'flyer0', s: 'spiky0' }
/** A moving platform is 3 blocks wide, drawn from its middle. */
export const LIFTS = 'mu'
const count = (rooms: string[][], letters: string) => rooms.flat().join('').split('').filter((c) => letters.includes(c)).length
const swap = (rows: string[], from: string, to = '.') => rows.map((r) => r.replaceAll(from, to))
const put = (rows: string[], x: number, y: number, letter: string) => rows.map((r, i) => i === y ? r.slice(0, x) + letter + r.slice(x + 1) : r)
export const plainRoom = () => Array.from({ length: ROWS }, (_, i) => (i < 9 ? '.' : '#').repeat(COLS))

/** Where somebody can stand near a column: the lowest free place above ground. */
function standing(rows: string[], x: number): number {
  for (let y = ROWS - 1; y > 0; y--) if ('#='.includes(rows[y][x]) && rows[y - 1][x] === '.') return y - 1
  return 8
}

/** One start in the first screen and one door in the last, whatever was moved, added or taken out. */
export function tidy(rooms: string[][]): string[][] {
  return rooms.map((rows, n) => {
    let out = rows
    if (n > 0) out = swap(out, 'P')
    else if (!count([out], 'P')) out = put(out, 1, standing(out, 1), 'P')
    if (n < rooms.length - 1) out = swap(out, 'E')
    else if (!count([out], 'E')) out = put(out, COLS - 2, standing(out, COLS - 2), 'E')
    if (n < rooms.length - 1) out = swap(out, 'B')
    return out
  })
}

/** A block at a place. There is only one start, one door and one boss, so drawing them moves them. The first two can't be painted over. */
export function withBlock(rooms: string[][], n: number, x: number, y: number, letter: string): string[][] {
  const now = rooms[n]?.[y]?.[x]
  if (now === undefined || now === letter || now === 'P' || now === 'E') return rooms
  if (letter === 'P' && n > 0 || 'EB'.includes(letter) && n < rooms.length - 1) return rooms
  return rooms.map((rows, i) => i !== n ? rows : put('PEB'.includes(letter) ? swap(rows, letter) : rows, x, y, letter))
}

export function mistake(level: PlatformLevel): string {
  const crowded = level.rooms.findIndex((r) => count([r], 'wjfs' + LIFTS) > MAX_FOES)
  if (crowded >= 0) return `Screen ${crowded + 1} has more than ${MAX_FOES} enemies and moving platforms.`
  const tight = level.rooms.findIndex((r) => r.some((row) => [...row].some((c, x) => LIFTS.includes(c)
    && (x < 1 || x > COLS - 2 || '#=H'.includes(row[x - 1]) || '#=H'.includes(row[x + 1])))))
  if (tight >= 0) return `Screen ${tight + 1}: a moving platform is 3 blocks wide and needs a free block at both sides.`
  const last = level.rooms[level.rooms.length - 1], y = last.findIndex((r) => r.includes('B')), x = y < 0 ? 0 : last[y].indexOf('B')
  if (y >= 0 && (y < 4 || y > ROWS - 2 || x < 1 || x > COLS - 2 || ![x - 1, x, x + 1].every((c) => '#=H'.includes(last[y + 1][c])))) return 'A boss is 3 blocks wide: it needs ground below all of it, and 4 rows above it.'
  if (count(level.rooms, 'K') > MAX_KEYS) return `A level has at most ${MAX_KEYS} keys.`
  if (count(level.rooms, 'o') > MAX_COINS) return `A level has at most ${MAX_COINS} coins.`
  return ''
}

export function summary(level: PlatformLevel): string {
  const some = (n: number, word: string, many = `${word}s`) => `${n || 'no'} ${n === 1 ? word : many}`
  const lifts = count(level.rooms, LIFTS)
  return `${some(count(level.rooms, 'K'), 'key')}, ${some(count(level.rooms, 'o'), 'coin')}, ${lifts ? `${some(lifts, 'moving platform')}, ` : ''}${some(count(level.rooms, 'wjfs'), 'enemy', 'enemies')}${count(level.rooms, 'B') ? ' and a boss' : ''}`
}

/** The look "auto" stands for, as theme_of in design.py finds it. */
const WORDS: [string, RegExp][] = [
  ['snow', /\bsnow\w*|\bice\b|\bicy\b|\bfrozen\b|\bfrost\w*|\bwinter\b|\bglacier\b|\barctic\b/i],
  ['cave', /\bcav(?:e|es|ern|erns)\b|\bmines?\b|\bunderground\b|\btunnels?\b|\bcrystals?\b/i],
  ['castle', /\bcastles?\b|\bdungeons?\b|\btowers?\b|\bknights?\b|\bfortress\b|\btemples?\b/i],
  ['works', /\bfactor(?:y|ies)\b|\bmachines?\b|\brobots?\b|\bworks\b|\bsteel\b|\bpipes?\b|\bcity\b|\boffices?\b|\bspace\b/i],
  ['woods', /\bwoods?\b|\bforests?\b|\bjungle\b|\bgarden\b|\bhills?\b|\bmeadows?\b|\btrees?\b/i],
]
export function lookOf(level: PlatformLevel, n: number, game: string): string {
  if (level.theme !== 'auto') return level.theme
  return WORDS.find(([, p]) => p.test(level.name))?.[0] ?? (game === 'auto' ? ['woods', 'cave', 'castle', 'snow', 'works'][n % 5] : game)
}
