/** Browser games: one web page that holds the engine and, apart from it, the data of one game. Here that data is read, checked and
 * put back, so that somebody can make a game of their own from a finished one. The engine is never touched. */
export interface WebHero { name: string; role: string; sprite: string; weapon: string; special: string; speed: number; lines: string[] }
export interface WebLevel { id: string; name: string; theme: string; music: string; signs: string[]; parts: string[][]; rooms: string[][] }
export interface WebGame {
  format: string; title: string; save: string; banners?: string[]; credits: string[]; menu: string[]; story: string[]; heroes: WebHero[]
  items: Record<string, { name: string }>; enemies: Record<string, { name: string; w: number; h: number; speed: number; points: number }>
  texts: Record<string, string | string[]>; levels: WebLevel[]; music: Record<string, { bpm: number; lead: string; [k: string]: unknown }>; try?: number
}
export const FORMAT = 'retropilot-platform-1', WIDE = 20, HIGH = 11
export const GAMES = [{ id: 'super-crm-brothers', title: 'Super CRM Brothers', summary: 'A side-scrolling platform game for the browser: four levels, three heroes and a boss.' }]
export const BANNERS = 20, BANNER_WIDE = 24
export const pageOf = (id: string) => `/games/${id}/index.html`

export const TOOLS: [letter: string, label: string][] = [
  ['.', 'Nothing'], ['#', 'Ground'], ['B', 'Block'], ['=', 'Platform'], ['C', 'Cabinet (breaks)'], ['D', 'Falling cell'], ['>', 'Belt right'], ['<', 'Belt left'], ['^', 'Spikes'], ['e', 'Error message'],
  ['R', 'Turning platform'], ['O', 'Circling platforms'], ['o', 'Card'], ['q', 'Lead'], ['h', 'Hidden lead'], ['s', 'Opportunity'], ['$', 'Deal'], ['f', 'Speed'], ['x', 'Shield'], ['r', 'Helper robot'], ['c', 'Extra life'],
  ['m', 'Slime'], ['t', 'Twins'], ['p', 'Flyer'], ['g', 'Thrower'], ['z', 'Copier'], ['Z', 'Grower'],
  ['P', 'Start'], ['K', 'Checkpoint'], ['E', 'Exit'], ['W', 'Billboard'], ['1', 'Door A'], ['2', 'Door B'], ['3', 'Secret door'], ['4', 'Way back'], ['T', 'Target'], ['X', 'Gate of the target'], ['A', 'Start at the boss'], ['Y', 'Switch'],
]
const LETTERS = new Set(TOOLS.map(([l]) => l)), ONE = new Set('PE1234AK')
export const THEMES: [string, string][] = [['fields', 'Park and brick houses'], ['dungeon', 'Subway'], ['dusk', 'Harbor and bridge at dusk'], ['fortress', 'City at night']]
const TUNES = ['title', 'overworld', 'dungeon', 'boss']

const DATA = /(<script id="game" type="application\/json">)([\s\S]*?)(<\/script>)/
/** The data of a game from its page, or from a file with the data alone. Only data is taken from a file, never a program. */
export function readGame(text: string): WebGame {
  const found = text.trimStart().startsWith('{') ? text : DATA.exec(text)?.[2]
  if (!found) throw new Error('There is no game in this file.')
  let game: WebGame
  try { game = JSON.parse(found) as WebGame } catch { throw new Error('The data of this game is damaged.') }
  const wrong = damage(game)
  if (wrong) throw new Error(wrong)
  return game
}

/** The page of a game with other data in it. */
export function writeGame(page: string, game: WebGame): string {
  const json = JSON.stringify(game, null, 1).replace(/</g, '\\u003c').replace(/\u2028|\u2029/g, ' ')
  const title = game.title.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`)
  return page.replace(DATA, (_, a: string, _b, c: string) => `${a}\n${json}\n${c}`).replace(/<title>[^<]*<\/title>/, () => `<title>${title}</title>`)
}

const lines = (v: unknown, n: number, wide: number) => Array.isArray(v) && v.length <= n && v.every((x) => typeof x === 'string' && x.length <= wide)
const maps = (v: unknown) => Array.isArray(v) && v.every((p) => Array.isArray(p) && p.length === HIGH && p.every((r) => typeof r === 'string' && r.length === WIDE && [...r].every((c) => LETTERS.has(c))))
/** Why the engine could not read this. Empty: it can. */
export function damage(g: WebGame): string {
  if (!g || typeof g !== 'object' || g.format !== FORMAT) return 'This is not a game of this kind.'
  if (typeof g.title !== 'string' || !g.title.trim() || g.title.length > 70) return 'The title needs 1 to 70 letters.'
  if (g.title.split(':')[0].length > 48) return 'The name before the colon has at most 48 letters.'
  if (typeof g.save !== 'string' || !/^[a-z0-9-]{1,60}$/.test(g.save)) return 'The name for saved games is wrong.'
  if (!lines(g.credits, 2, 52) || !lines(g.menu, 3, 20) || g.menu.length !== 3) return 'The two lines at the bottom have at most 52 letters.'
  if (!lines(g.story, 10, 44)) return 'The story has at most 10 lines of 44 letters.'
  if (!Array.isArray(g.heroes) || g.heroes.length < 1 || g.heroes.length > 3 || !g.heroes.every((h) => h && typeof h.name === 'string' && h.name.length > 0 && h.name.length <= 7 && typeof h.role === 'string' && h.role.length <= 24
    && ['jp', 'michal', 'daria'].includes(h.sprite) && ['blaster', 'boomerang', 'plane'].includes(h.weapon) && ['slow', 'reveal', 'agents'].includes(h.special) && h.speed >= 1.5 && h.speed <= 2.5 && lines(h.lines, 4, 23))) return 'A hero needs a name of 1 to 7 letters, a role of at most 24, and at most 4 lines of 23 letters.'
  if (g.banners !== undefined && !lines(g.banners, BANNERS, BANNER_WIDE)) return `There are at most ${BANNERS} banners of ${BANNER_WIDE} letters.`
  if (!g.items || !['f', 'x', 'r', 'c'].every((k) => typeof g.items[k]?.name === 'string' && g.items[k].name.length <= 48)) return 'A thing has a name of at most 48 letters.'
  if (!g.enemies || !['m', 't', 'p', 'g', 'z', 'Z'].every((k) => { const e = g.enemies[k]; return e && [e.w, e.h, e.speed, e.points].every(Number.isFinite) && e.w >= 8 && e.w <= 24 && e.h >= 8 && e.h <= 24 && e.speed >= 0 && e.speed <= 2 })) return 'The enemies are damaged.'
  if (!g.texts || !TEXTS.every(([k, , many, wide]) => many ? lines(g.texts[k], many, wide) : typeof g.texts[k] === 'string' && g.texts[k].length <= wide)) return 'One of the texts is missing or too long.'
  if (!g.music || !TUNES.every((k) => { const m = g.music[k]; return m && m.bpm >= 40 && m.bpm <= 240 && typeof m.lead === 'string' && m.lead.length < 4000 && m.lead.split(' ').every((x) => /^([A-G]#?\d|\.):\d{1,2}$/.test(x)) && typeof m.chords === 'string' && m.chords.split(' ').every((x) => /^[A-G]#?m?$/.test(x)) && typeof m.bass === 'string' && typeof m.drums === 'string' && typeof m.duty === 'number' })) return 'The music is damaged.'
  if (!Array.isArray(g.levels) || g.levels.length < 1 || g.levels.length > 12) return 'A game has 1 to 12 levels.'
  for (const l of g.levels) if (!l || typeof l.id !== 'string' || l.id.length > 5 || typeof l.name !== 'string' || l.name.length > 40 || !THEMES.some(([t]) => t === l.theme) || !TUNES.includes(l.music) || !lines(l.signs, 40, 29) || !maps(l.parts) || l.parts.length < 1 || l.parts.length > 20 || !maps(l.rooms ?? []) || (l.rooms ?? []).length > 4) return `Level ${l?.id ?? ''} is damaged.`
  return ''
}
/** Texts a person may change: key, label, lines (0: a single text), letters in a line. */
export const TEXTS: [key: string, label: string, lines: number, wide: number][] = [
  ['boss', 'What the boss says', 2, 36], ['bossname', 'Name of the boss', 0, 14], ['freed', 'What the freed friend says', 2, 36], ['crystal', 'What you win', 2, 36], ['end', 'The end: two lines', 2, 26], ['soon', 'Below it', 0, 24],
  ['creeper', 'What the grower says', 2, 20], ['over', 'Game over', 5, 48], ['again', 'Go on', 0, 16], ['quit', 'Stop', 0, 16], ['churn', 'A lost life', 0, 26], ['pit', 'A fall', 0, 26], ['clear', 'Level done', 0, 26], ['choose', 'Choice of the hero', 0, 26],
  ['sat', 'Health', 0, 12], ['checkpoint', 'Checkpoint', 0, 40], ['secret', 'A secret', 0, 40], ['paused', 'Pause', 0, 11], ['cards', 'Cards', 0, 24], ['leads', 'Leads', 0, 24], ['enemies', 'Enemies', 0, 24], ['secrets', 'Secrets', 0, 24], ['total', 'Score', 0, 20], ['name', 'High score', 0, 48],
]

const ROLES: Record<string, string> = { jp: 'THE INVENTOR', michal: 'THE EXPLORER', daria: 'THE PILOT' }
const WEAPON: Record<string, string[]> = { blaster: ['BLASTER', 'Shoots straight and far'], boomerang: ['BOOMERANG', 'Fetches items for you'], plane: ['PAPER PLANES', 'Steer toward the target'] }
const SPECIAL: Record<string, string[]> = { slow: ['SPECIAL: SLOW TIME', 'Enemies at half speed'], reveal: ['SPECIAL: DISCOVERY', 'Shows hidden things'], agents: ['SPECIAL: HELPERS', 'Bring items to you'] }
/** A start for somebody's own game: the levels, rules, pictures and music stay, names and brands of the first maker go. */
export function neutral(g: WebGame, id: string): WebGame {
  return {
    ...structuredClone(g), title: 'My Platform Game', save: `my-game-${id}`, credits: ['Made by me', 'Made with RetroPilot'], banners: ['YOUR BANNER HERE'],
    story: ['OUR TOWN IS IN TROUBLE!', '', 'A giant has taken our friend', 'and the bright crystals.', '', 'Brave heroes set out', 'to bring them back...'],
    heroes: g.heroes.map((h, i) => ({ ...h, name: ['ALEX', 'BO', 'CLEO'][i], role: ROLES[h.sprite] ?? '', lines: [...WEAPON[h.weapon], ...SPECIAL[h.special]] })),
    items: { f: { name: 'FASTER!' }, x: { name: 'SHIELD!' }, r: { name: 'A HELPER IS WITH YOU!' }, c: { name: 'EXTRA LIFE!' } },
    texts: { ...g.texts, sat: 'HEALTH', checkpoint: 'CHECKPOINT!', creeper: ['I am still', 'growing.'], churn: 'OH NO!', pit: 'WATCH YOUR STEP', over: ['GAME OVER', '', 'Do you want to', 'try again?'], boss: ['You will never', 'get past me!'], bossname: 'THE GIANT', freed: ['Thank you!', 'I knew you would come.'], crystal: ['You won the first', 'BRIGHT CRYSTAL!'], end: ['WORLD 1 IS DONE', 'WELL PLAYED'], soon: 'THANKS FOR PLAYING', choose: 'WHO GOES FIRST?', cards: 'CARDS', leads: 'FINDS', clear: 'LEVEL DONE!' },
    enemies: Object.fromEntries(Object.entries(g.enemies).map(([k, e]) => [k, { ...e, name: TOOLS.find(([l]) => l === k)?.[1] ?? k }])),
    levels: g.levels.map((l, i) => ({ ...structuredClone(l), name: `LEVEL NUMBER ${i + 1}`, signs: l.signs.map(() => 'YOUR SIGN|HERE') })),
  }
}

/** One letter in a level. What exists once moves; screens count through the level and then through its extra rooms. */
export function paint(level: WebLevel, screen: number, x: number, y: number, letter: string): WebLevel {
  const all = [...level.parts, ...level.rooms], now = all[screen]?.[y]?.[x]
  if (now === undefined || now === letter || 'PE'.includes(now) || 'PE'.includes(letter) && screen >= level.parts.length) return level
  const next = all.map((p) => ONE.has(letter) ? p.map((r) => r.replaceAll(letter, '.')) : p)
  next[screen] = next[screen].map((r, j) => j === y ? r.slice(0, x) + letter + r.slice(x + 1) : r)
  return { ...level, parts: next.slice(0, level.parts.length), rooms: next.slice(level.parts.length) }
}

const SOLID = '#BCXD><'
export interface LevelCheck { problems: string[]; warnings: string[]; steps: number; crowd: number }
/** Plays no game, it only looks at the level: is there a way from the start to the exit with gaps of at most 4 blocks and climbs of at
 * most 3, can the exit still be reached from every place one can get to, and are the secrets within reach? */
export function checkLevel(level: WebLevel): LevelCheck {
  const parts = [...level.parts, ...level.rooms], m = Array.from({ length: HIGH }, (_, y) => parts.map((p) => p[y]).join('')), w = m[0].length, main = level.parts.length * WIDE
  const at = (x: number, y: number) => y < 0 || y >= HIGH || x < 0 || x >= w ? '.' : m[y][x]
  const all = (c: string) => { const o: [number, number][] = []; m.forEach((r, y) => [...r].forEach((q, x) => { if (q === c) o.push([x, y]) })); return o }
  const problems: string[] = [], warnings: string[] = [], [start] = all('P'), [exit] = all('E')
  if (all('P').length !== 1) problems.push('A level needs one start.')
  if (all('E').length !== 1) problems.push('A level needs one exit.')
  const boss = all('A').length > 0
  if (boss && (all('Y').length !== 3 || new Set(all('Y').map(([x]) => x)).size !== 3)) problems.push('The boss needs three switches, each in a column of its own.')
  if (boss && all('A')[0][0] < main) problems.push('The start at the boss belongs in an extra room.')
  if (all('3').length !== all('4').length) problems.push('A secret door needs a way back, and the other way round.')
  if (all('1').length !== all('2').length) problems.push('Door A and door B belong together.')
  if (all('T').length > 0 !== all('X').length > 0) warnings.push('A target opens gates: use both or none.')
  let crowd = 0, where = 0
  const moving = [...'mtpgzZRO'].flatMap((c) => all(c).map(([x]) => [x, 'tOzg'.includes(c) ? 2 : 1]))
  for (let a = 0; a < w; a++) { const n = moving.filter(([x]) => x >= a && x < a + WIDE + 2).reduce((s, [, k]) => s + k, 0); if (n > crowd) { crowd = n; where = a } }
  if (crowd > 5) warnings.push(`Around column ${where + 10} more than 5 things can move at once; some of them will come late.`)
  if (problems.length) return { problems, warnings, steps: 0, crowd }

  const plank = new Set([...all('R').map((p) => [p, 1] as const), ...all('O').map((p) => [p, 2] as const)].flatMap(([[x, y], r]) => Array.from({ length: 2 * r + 1 }, (_, i) => `${x + i - r},${y}`)))
  const region = (x: number) => x < main ? -1 : Math.floor((x - main) / WIDE)
  const walk = (gates: boolean) => {
    const solid = (x: number, y: number) => { const c = at(x, y); return c !== '.' && SOLID.includes(c) && c !== 'C' && !(gates && c === 'X') }
    const stand = (x: number, y: number) => x >= 0 && x < w && y >= 0 && y <= HIGH - 2 && !solid(x, y) && !solid(x, y - 1) && (solid(x, y + 1) || '=C'.includes(at(x, y + 1)) || plank.has(`${x},${y + 1}`) || plank.has(`${x},${y}`))
    const clear = (x0: number, y0: number, x1: number, y1: number) => {
      const s = Math.sign(x1 - x0)
      for (let top = Math.min(y0, y1); top >= Math.max(-2, y0 - 3); top--) {
        let ok = true
        for (let y = y0; y >= top && ok; y--) ok = !solid(x0, y) && !solid(x0, y - 1)
        for (let x = x0 + s; s && x !== x1 + s && ok; x += s) ok = !solid(x, top) && !solid(x, top - 1)
        for (let y = top; y <= y1 && ok; y++) ok = !solid(x1, y)
        if (ok) return true
      }
      return false
    }
    const doors = [['1', '2'], ['2', '1'], ['3', '4'], ['4', '3']].filter(([a, b]) => all(a).length && all(b).length).map(([a, b]) => [all(a)[0], all(b)[0]])
    const steps = (x: number, y: number) => {
      const out: string[] = []
      for (const [a, b] of doors) if (a[0] === x && a[1] === y && stand(b[0], b[1])) out.push(b.join())
      for (let gap = 0; gap <= 4; gap++) for (const s of [1, -1]) for (let j = y - 3; j <= HIGH - 2; j++) { const i = x + s * (gap + 1); if (region(i) === region(x) && stand(i, j) && clear(x, y, i, j)) out.push(`${i},${j}`) }
      return out
    }
    const seen = new Map([[start.join(), 0]]), back = new Map<string, string[]>(), line = [start.join()]
    for (let k = 0; k < line.length; k++) { const [x, y] = line[k].split(',').map(Number); for (const q of steps(x, y)) { back.set(q, [...back.get(q) ?? [], line[k]]); if (!seen.has(q)) { seen.set(q, seen.get(line[k])! + 1); line.push(q) } } }
    return { seen, back, stand }
  }
  const { seen, back, stand } = walk(false), goal = exit.join()
  if (!stand(start[0], start[1])) problems.push('There is no ground below the start.')
  if (!seen.has(goal)) { const far = Math.max(...[...seen.keys()].map((k) => Number(k.split(',')[0])).filter((x) => x < main)); problems.push(`The exit can't be reached: the way ends near column ${far + 1} (screen ${Math.floor(far / WIDE) + 1}).`); return { problems, warnings, steps: 0, crowd } }
  const home = new Set([goal]), line = [goal]
  while (line.length) for (const q of back.get(line.pop()!) ?? []) if (!home.has(q)) { home.add(q); line.push(q) }
  const trap = [...seen.keys()].find((k) => !home.has(k))
  if (trap) problems.push(`One can get stuck at column ${Number(trap.split(',')[0]) + 1}, row ${Number(trap.split(',')[1]) + 1}.`)
  const wide = walk(true).seen, spots = [...wide.keys()].map((k) => k.split(',').map(Number))
  for (const [c, name] of [['K', 'The checkpoint'], ['3', 'The secret door']]) for (const p of all(c)) if (!wide.has(p.join())) problems.push(`${name} stands where nobody can go.`)
  for (const [x, y] of all('T')) if (!spots.some(([a, b]) => (b === y || b === y + 1) && Math.abs(a - x) <= 16)) warnings.push('The target may be out of reach.')
  const lost = [...'oqs$fxrch'].flatMap(all).filter(([x, y]) => !spots.some(([a, b]) => Math.abs(a - x) <= 3 && b - y >= -1 && b - y <= 4 && region(a) === region(x))).filter(([x]) => !boss || region(x) !== region(all('A')[0][0]))
  if (lost.length) warnings.push(`${lost.length} thing${lost.length > 1 ? 's' : ''} can't be reached, the first at column ${lost[0][0] + 1}.`)
  return { problems, warnings, steps: seen.get(goal)!, crowd }
}
