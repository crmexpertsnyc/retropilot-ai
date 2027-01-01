/** Browser games: one web page that holds the engine and, apart from it, the data of one game. Here that data is read, checked and
 * put back, so that somebody can make a game of their own from a finished one. The engine is never touched. */
/** How a hero looks: head and body as rows of 16 letters (a color each, a dot is see-through), and the rest of the figure. */
export interface WebLook { head: string[]; body: string[]; build: 'broad' | 'slim'; tall: number; sleeve: string; hand: string; trousers: string }
export interface WebHero { look?: WebLook; knows?: string; name: string; role: string; sprite: string; weapon: string; special: string; speed: number; lines: string[] }
/** What a level teaches: a heading and up to three lines, and a question about it. The right answer opens the next level. */
export interface WebQuiz { ask: string[]; answers: string[]; right: number }
/** `secrets`: what the target and the secret door of a level tell, for the book in the menu. */
export interface WebLevel { lesson?: string[]; quiz?: WebQuiz; secrets?: string[][]; id: string; name: string; theme: string; music: string; signs: string[]; parts: string[][]; rooms: string[][] }
export interface WebGame {
  format: string; title: string; save: string; harbor?: { sign: string; lines: string[] }; banners?: string[]; credits: string[]; menu: string[]; story: string[]; heroes: WebHero[]
  items: Record<string, { name: string }>; enemies: Record<string, { name: string; w: number; h: number; speed: number; points: number }>
  texts: Record<string, string | string[]>; levels: WebLevel[]; music: Record<string, { bpm: number; lead: string; [k: string]: unknown }>; try?: number
}
export const FORMAT = 'retropilot-platform-1', WIDE = 20, HIGH = 11
/** `c64`: the game for the real C64 that belongs to a browser game, by the id of its example. */
export const GAMES = [{
  id: 'super-crm-brothers', title: 'Super CRM Brothers', summary: 'A side-scrolling platform game for the browser: five levels, twelve heroes and a boss. Each level teaches one product.',
  c64: {
    example: 'super-crm-brothers', title: 'CRM Quest: Pipeline Run',
    about: 'A web page cannot run on a C64, so Super CRM Brothers has a C64 game of its own: the same twelve heroes, from the Staten Island Ferry across New York, in five levels with a boss. One or two players.',
    differs: 'It is a smaller game: each level has a lesson, a question, a large picture and two secret rooms, but the special moves are only in the browser. It runs on every C64, so it does not use the extra memory of the C64 Ultimate yet.',
  },
}]
export const onC64 = (id: string) => `/play-on-c64/${id}`
export const BANNERS = 20, BANNER_WIDE = 24, HEROES = 24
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

export const PAINT: [letter: string, name: string, color: string][] = [
  ['0', 'Black', '#000000'], ['1', 'White', '#ffffff'], ['2', 'Red', '#813338'], ['3', 'Cyan', '#75cec8'], ['4', 'Purple', '#8e3c97'], ['5', 'Green', '#56ac4d'], ['6', 'Blue', '#2e2c9b'], ['7', 'Yellow', '#edf171'], ['8', 'Orange', '#8e5029'], ['9', 'Brown', '#553800'],
  ['a', 'Light red', '#c46c71'], ['b', 'Dark grey', '#4a4a4a'], ['c', 'Grey', '#7b7b7b'], ['d', 'Light green', '#a9ff9f'], ['e', 'Light blue', '#706deb'], ['f', 'Light grey', '#b2b2b2'], ['g', 'Light skin', '#f2cbb0'],
]
export const TALLEST = 4
const drawn = (v: unknown, n: number) => Array.isArray(v) && v.length === n && v.every((r) => typeof r === 'string' && /^[0-9a-g.]{16}$/.test(r))
const looksRight = (l: WebLook) => l && drawn(l.head, 10) && drawn(l.body, 6) && ['broad', 'slim'].includes(l.build) && Number.isInteger(l.tall) && l.tall >= 0 && l.tall <= TALLEST && [l.sleeve, l.hand, l.trousers].every((c) => typeof c === 'string' && /^[0-9a-g]$/.test(c))
/** A game made before heroes had looks of their own gets those of the shipped game. */
export function dressed(g: WebGame, shipped: WebGame): WebGame {
  return g.heroes.every((h) => h.look) ? g : { ...g, heroes: g.heroes.map((h) => ({ ...h, look: h.look ?? structuredClone(shipped.heroes.find((x) => x.sprite === h.sprite)?.look) })) }
}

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

/** Pictures of the engine: a hero with such a name would paint over them. */
const ENGINE_PICTURES = new Set(['captive', 'cage', 'crystal', 'ferry', 'hall', 'harbor', 'switch', 'save', 'door', 'exit', 'arrow', 'hub', 'puff', 'robot'])
const lines = (v: unknown, n: number, wide: number) => Array.isArray(v) && v.length <= n && v.every((x) => typeof x === 'string' && x.length <= wide)
const maps = (v: unknown) => Array.isArray(v) && v.every((p) => Array.isArray(p) && p.length === HIGH && p.every((r) => typeof r === 'string' && r.length === WIDE && [...r].every((c) => LETTERS.has(c))))
/** A page of the book: a heading and up to three lines. */
const card = (v: unknown) => lines(v, 4, 44) && (v as string[]).length > 0 && (v as string[])[0].trim().length > 0
/** Why the engine could not read this. Empty: it can. */
export function damage(g: WebGame): string {
  if (!g || typeof g !== 'object' || g.format !== FORMAT) return 'This is not a game of this kind.'
  if (typeof g.title !== 'string' || !g.title.trim() || g.title.length > 70) return 'The title needs 1 to 70 letters.'
  if (g.title.split(':')[0].length > 48) return 'The name before the colon has at most 48 letters.'
  if (typeof g.save !== 'string' || !/^[a-z0-9-]{1,60}$/.test(g.save)) return 'The name for saved games is wrong.'
  if (!lines(g.credits, 2, 52) || !lines(g.menu, 3, 20) || g.menu.length !== 3) return 'The two lines at the bottom have at most 52 letters.'
  if (!lines(g.story, 10, 44)) return 'The story has at most 10 lines of 44 letters.'
  if (!Array.isArray(g.heroes) || g.heroes.length < 1 || g.heroes.length > HEROES || new Set(g.heroes.map((h) => h?.sprite)).size !== g.heroes.length || !g.heroes.every((h) => h && typeof h.name === 'string' && h.name.length > 0 && h.name.length <= 8 && typeof h.role === 'string' && h.role.length <= 24
    && typeof h.sprite === 'string' && /^[a-z]{2,10}\d{0,2}$/.test(h.sprite) && !ENGINE_PICTURES.has(h.sprite.replace(/\d+$/, '')) && (h.knows === undefined || typeof h.knows === 'string' && h.knows.length <= 48) && ['blaster', 'boomerang', 'plane'].includes(h.weapon) && ['slow', 'reveal', 'agents'].includes(h.special) && h.speed >= 1.5 && h.speed <= 2.5 && lines(h.lines, 4, 23))) return 'A hero needs a name of 1 to 8 letters, a role of at most 24, and at most 4 lines of 23 letters.'
  if (g.heroes.some((h) => h.look !== undefined && !looksRight(h.look))) return 'The picture of a hero is damaged.'
  if (g.harbor !== undefined && !(g.harbor && typeof g.harbor.sign === 'string' && g.harbor.sign.length <= 24 && lines(g.harbor.lines, 4, 40))) return 'The ferry has a name of at most 24 letters and at most 4 lines of 40 letters.'
  if (g.banners !== undefined && !lines(g.banners, BANNERS, BANNER_WIDE)) return `There are at most ${BANNERS} banners of ${BANNER_WIDE} letters.`
  if (!g.items || !['f', 'x', 'r', 'c'].every((k) => typeof g.items[k]?.name === 'string' && g.items[k].name.length <= 48)) return 'A thing has a name of at most 48 letters.'
  if (!g.enemies || !['m', 't', 'p', 'g', 'z', 'Z'].every((k) => { const e = g.enemies[k]; return e && [e.w, e.h, e.speed, e.points].every(Number.isFinite) && e.w >= 8 && e.w <= 24 && e.h >= 8 && e.h <= 24 && e.speed >= 0 && e.speed <= 2 })) return 'The enemies are damaged.'
  if (!g.texts || !TEXTS.every(([k, , many, wide]) => many ? lines(g.texts[k], many, wide) : typeof g.texts[k] === 'string' && g.texts[k].length <= wide)) return 'One of the texts is missing or too long.'
  if (!g.music || !TUNES.every((k) => { const m = g.music[k]; return m && m.bpm >= 40 && m.bpm <= 240 && typeof m.lead === 'string' && m.lead.length < 4000 && m.lead.split(' ').every((x) => /^([A-G]#?\d|\.):\d{1,2}$/.test(x)) && typeof m.chords === 'string' && m.chords.split(' ').every((x) => /^[A-G]#?m?$/.test(x)) && typeof m.bass === 'string' && typeof m.drums === 'string' && typeof m.duty === 'number' })) return 'The music is damaged.'
  if (!Array.isArray(g.levels) || g.levels.length < 1 || g.levels.length > 12) return 'A game has 1 to 12 levels.'
  for (const l of g.levels) if (!l || typeof l.id !== 'string' || l.id.length > 5 || typeof l.name !== 'string' || l.name.length > 40 || !THEMES.some(([t]) => t === l.theme) || !TUNES.includes(l.music) || !lines(l.signs, 40, 29) || !maps(l.parts) || l.parts.length < 1 || l.parts.length > 20 || !maps(l.rooms ?? []) || (l.rooms ?? []).length > 4) return `Level ${l?.id ?? ''} is damaged.`
  for (const l of g.levels) if (l.lesson !== undefined && !card(l.lesson) || l.secrets !== undefined && !(Array.isArray(l.secrets) && l.secrets.length === 2 && l.secrets.every(card)) || l.quiz !== undefined && !(l.quiz && lines(l.quiz.ask, 2, 48) && lines(l.quiz.answers, 3, 36) && l.quiz.answers.length > 1 && l.quiz.answers.every((x) => x.trim()) && Number.isInteger(l.quiz.right) && l.quiz.right >= 0 && l.quiz.right < l.quiz.answers.length)) return `What level ${l.id} teaches is damaged: a heading and 3 lines of 44 letters, a question and 2 or 3 answers of 36.`
  return ''
}
/** Texts a person may change: key, label, lines (0: a single text), letters in a line. */
export const TEXTS: [key: string, label: string, lines: number, wide: number][] = [
  ['boss', 'What the boss says', 2, 36], ['bossname', 'Name of the boss', 0, 14], ['freed', 'What the freed friend says', 2, 36], ['crystal', 'What you win', 2, 36], ['end', 'The end: two lines', 2, 26], ['soon', 'Below it', 0, 24],
  ['creeper', 'What the grower says', 2, 20], ['over', 'Game over', 5, 48], ['again', 'Go on', 0, 16], ['quit', 'Stop', 0, 16], ['churn', 'A lost life', 0, 26], ['pit', 'A fall', 0, 26], ['clear', 'Level done', 0, 26], ['choose', 'Choice of the hero', 0, 26],
  ['sat', 'Health', 0, 12], ['checkpoint', 'Checkpoint', 0, 40], ['secret', 'A secret', 0, 40], ['paused', 'Pause', 0, 11], ['cards', 'Cards', 0, 24], ['leads', 'Leads', 0, 24], ['enemies', 'Enemies', 0, 24], ['secrets', 'Secrets', 0, 24], ['total', 'Score', 0, 20], ['name', 'High score', 0, 48],
]

const NAMES = ['ALEX', 'BO', 'CLEO', 'DREW', 'EVE', 'FINN', 'GIA', 'HUGO', 'IVY', 'JAY', 'KIT', 'LEO']
const ROLES: Record<string, string> = { jp: 'THE INVENTOR', michal: 'THE EXPLORER', daria: 'THE PILOT' }
const WEAPON: Record<string, string[]> = { blaster: ['BLASTER', 'Shoots straight and far'], boomerang: ['BOOMERANG', 'Fetches items for you'], plane: ['PAPER PLANES', 'Steer toward the target'] }
const SPECIAL: Record<string, string[]> = { slow: ['SPECIAL: SLOW TIME', 'Enemies at half speed'], reveal: ['SPECIAL: DISCOVERY', 'Shows hidden things'], agents: ['SPECIAL: HELPERS', 'Bring items to you'] }
/** A start for somebody's own game: the levels, rules, pictures and music stay, names and brands of the first maker go. */
export function neutral(g: WebGame, id: string): WebGame {
  return {
    ...structuredClone(g), title: 'My Platform Game', save: `my-game-${id}`, credits: ['Made by me', 'Made with RetroPilot'], banners: ['YOUR BANNER HERE'], ...(g.harbor && { harbor: { sign: 'HARBOR FERRY', lines: ['ONE EVENING IN THE HARBOR', 'Friends take the ferry', 'to the big city.'] } }),
    story: ['OUR TOWN IS IN TROUBLE!', '', 'A giant has taken our friend', 'and the bright crystals.', '', 'Brave heroes set out', 'to bring them back...'],
    heroes: structuredClone(g.heroes).map((h, i) => ({ ...h, name: NAMES[i] ?? `HERO ${i + 1}`, role: ROLES[h.sprite] ?? 'A BRAVE FRIEND', knows: undefined, lines: [...WEAPON[h.weapon], ...SPECIAL[h.special]] })),
    items: { f: { name: 'FASTER!' }, x: { name: 'SHIELD!' }, r: { name: 'A HELPER IS WITH YOU!' }, c: { name: 'EXTRA LIFE!' } },
    texts: { ...g.texts, book: 'THINGS TO KNOW', sat: 'HEALTH', checkpoint: 'CHECKPOINT!', creeper: ['I am still', 'growing.'], churn: 'OH NO!', pit: 'WATCH YOUR STEP', over: ['GAME OVER', '', 'Do you want to', 'try again?'], boss: ['You will never', 'get past me!'], bossname: 'THE GIANT', freed: ['Thank you!', 'I knew you would come.'], crystal: ['You won the first', 'BRIGHT CRYSTAL!'], end: ['WORLD 1 IS DONE', 'WELL PLAYED'], soon: 'THANKS FOR PLAYING', choose: 'WHO GOES FIRST?', cards: 'CARDS', leads: 'FINDS', clear: 'LEVEL DONE!' },
    enemies: Object.fromEntries(Object.entries(g.enemies).map(([k, e]) => [k, { ...e, name: TOOLS.find(([l]) => l === k)?.[1] ?? k }])),
    levels: g.levels.map((l, i) => ({ ...structuredClone(l), lesson: undefined, quiz: undefined, secrets: undefined, name: `LEVEL NUMBER ${i + 1}`, signs: l.signs.map(() => 'YOUR SIGN|HERE') })),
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

/** The files for a web server: the page as index.html, and how to put it there. */
/** What lets a visitor install the game like an app and play it without internet. It works on a site with https. */
const WORKER = `const KEEP = 'game', FILES = ['./', 'manifest.webmanifest', 'icon.svg']
self.addEventListener('install', (e) => e.waitUntil(caches.open(KEEP + self.registration.scope).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())))
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()))
// the newest version when there is internet, else the one that was kept
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || !e.request.url.startsWith(self.registration.scope)) return
  e.respondWith(fetch(e.request).then((r) => { if (r.ok) { const copy = r.clone(); e.waitUntil(caches.open(KEEP + self.registration.scope).then((c) => c.put(e.request, copy))) } return r }).catch(() => caches.open(KEEP + self.registration.scope).then((c) => c.match(e.request, { ignoreSearch: true })).then((r) => r || Response.error())))
})
`
const HEAD = '<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon.svg"><script>if ("serviceWorker" in navigator && location.protocol === "https:" && window === top) navigator.serviceWorker.register("sw.js").catch(() => {})</script>\n'
export function webPackage(page: string, title: string): Record<string, string> {
  const name = title.split(':')[0].trim() || 'Game', letters = (name.toUpperCase().match(/\b[A-Z0-9]/g) ?? ['G']).slice(0, 2).join('')
  const manifest = { name, short_name: name.slice(0, 12).trim(), start_url: './', scope: './', display: 'fullscreen', background_color: '#101018', theme_color: '#101018', icons: [{ src: 'icon.svg', type: 'image/svg+xml', sizes: 'any', purpose: 'any' }] }
  return { 'index.html': page.replace('</head>', () => `${HEAD}</head>`), 'manifest.webmanifest': JSON.stringify(manifest, null, 1), 'sw.js': WORKER,
    'icon.svg': `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><path fill="#2e2c9b" d="M0 0h512v512H0z"/><path fill="#706deb" d="M32 32h448v448H32z"/><path fill="#2e2c9b" d="M64 64h384v384H64z"/><text x="256" y="330" font-family="monospace" font-weight="bold" font-size="220" text-anchor="middle" fill="#edf171">${letters}</text></svg>\n`,
    'HOW TO PUT IT ON THE WEB.txt': `${title}\n\nThe game is the file index.html. It needs no database, and it also runs alone. The small files beside it let visitors install the game like an app and play it without internet, on a site with https.\n\n${WAYS.map(([name, steps]) => `${name.toUpperCase()}\n${steps.map((s, i) => `${i + 1}. ${s}`).join('\n')}`).join('\n\n')}\n` }
}
export const WAYS: [name: string, steps: string[]][] = [
  ['WordPress on your own hosting', ['Open the file manager of your web host (or SFTP) and go to the folder of your site, often public_html.', 'Make a folder there, for example games/my-game, and upload the files into it.', 'Open yoursite.com/games/my-game/ to see that it runs.', 'On a WordPress page add a block “Custom HTML” and paste the embed code, with the address of your game in it.', 'Don’t use the media library: WordPress refuses HTML files there.']],
  ['WordPress.com, or no access to files', ['Put the game on one of the free hosts below.', 'Link to it with a button. The embed code works too if your plan allows iframes in “Custom HTML”.']],
  ['itch.io', ['Create a new project and choose “HTML” as its kind.', 'Upload the zip and tick “This file will be played in the browser”.', 'Set the size to 960 by 600 and allow the full screen button.']],
  ['Netlify, Cloudflare Pages or Vercel', ['Unpack the zip.', 'Netlify and Cloudflare Pages: drag the folder into “Deploy manually” or “Upload assets”. Vercel: run “vercel” in the folder.', 'You get an address to share, and can connect your own domain.']],
  ['GitHub Pages', ['Put the files into a repository.', 'Settings, Pages: publish from the main branch.']],
]
export function embedCode(address: string, title: string): string {
  const safe = (s: string) => s.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`)
  return `<iframe src="${safe(address.trim() || 'https://YOUR-SITE.com/games/my-game/')}" title="${safe(title)}" style="width:100%;max-width:960px;aspect-ratio:8/5;min-height:480px;border:0;display:block;margin:0 auto" allow="autoplay; fullscreen; gamepad" allowfullscreen loading="lazy"></iframe>`
}

/** One more hero: a copy of the last one, with a picture of its own. */
export function moreHeroes(g: WebGame): WebHero[] {
  const n = Array.from({ length: HEROES + 1 }, (_, i) => `hero${i + 1}`).find((x) => !g.heroes.some((h) => h.sprite === x))!
  return [...g.heroes, { ...structuredClone(g.heroes[g.heroes.length - 1]), sprite: n, name: 'NEW' }]
}
