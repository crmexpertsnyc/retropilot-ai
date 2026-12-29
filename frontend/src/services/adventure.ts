/** The world of an adventure as the editor changes it. The same data as backend/app/gamestudio/engines/adventure/world.py. Every function gives
 *  back a new world, so a step can be undone. People see names; the ids below them never change, so nothing breaks when a name does. */
export type Step = [number, number]
export type Verb = 'walk' | 'look' | 'take' | 'use' | 'talk' | 'open' | 'close' | 'give' | 'push' | 'pull'
export type Face = 'right' | 'left' | 'front'
export interface Place { at: Step; face: Face }
export interface Test { test: string; what: string; value: string | number }
export interface Deed { do: string; what: string; value: string | number; text: string; at: Step | null; face: Face | null }
interface Named { id: string; name: string; look: string; replies: Partial<Record<Verb, string>>; default: Verb }
export interface Item extends Named { room: string; at: Step; art: string; stand: Place | null; takes: boolean; alone: boolean; carried: boolean }
export interface Thing extends Named {
  at: Step; size: Step; states: Record<string, string>; state: string; stand: Place | null; to: string; arrive: Place | null; when: Test[]; blocked: string
}
export interface Look { hair: string; body: string; top: number; bottom: number }
export interface Person extends Named, Look { room: string; place: Place; present: boolean; stand: Place | null; talk: string }
export interface Rule { verb: Verb; what: string; other: string; when: Test[]; then: Deed[]; once: boolean }
export interface Room { id: string; name: string; colors: [number, number]; blocks: string[]; floor: string[]; decor: { art: string; at: Step }[]; objects: Thing[]; enter: Rule[] }
export interface Choice { say: string; when: Test[]; then: Deed[]; to: string; once: boolean }
export interface Part { id: string; who: string; say: string; choices: Choice[] }
export interface Talk { id: string; nodes: Part[] }
export interface Ending { id: string; title: string; text: string; good: boolean }
export interface Own { id: string; name: string; letter: string; size: Step; clear: boolean; colors: string; dots: string }
export interface World {
  hero: Look; room: string; place: Place; intro: string; rooms: Room[]; items: Item[]; actors: Person[]; flags: string[]; counters: string[]
  talks: Talk[]; rules: Rule[]; endings: Ending[]; hints: { when: Test[]; lines: string[] }[]; lines: Partial<Record<Verb, string>>; own: Own[]
}
export interface Fault { where: string; message: string; fix: string }
export interface Review {
  faults: Fault[]; blocks: { id: string; blocks: number; most: number }[] | null
  sizes: { bytes: number; most_bytes: number; variables: number; most_variables: number; code: number; parts: Record<string, number> } | null
  story: {
    verdict: 'solvable' | 'broken' | 'inconclusive'; states: number; dead: number; dead_way: string[]; never: string[]; findings: Fault[]
    endings: { id: string; title: string; good: boolean; way: string[] }[]
  } | null
}
export interface StoryState { vars: Record<string, number>; room: string; node?: [string, string] | null; ended?: string; arrive?: boolean; say?: boolean }
export interface StoryStep {
  state: Required<Pick<StoryState, 'vars' | 'room' | 'node' | 'ended'>>; said: { who: string; text: string }[]; changed: { name: string; from: number; to: number }[]
  looked: { source: string; fits: boolean[] }[]; answers: { n: number; say: string; ok: boolean; fits: boolean[] }[]
  things: { id: string; name: string; carried: boolean; pairs: boolean }[]; ending: { title: string; text: string; good: boolean } | null
}

export const WIDE = 20, HIGH = 8, FLOOR = 12
export const MOST = { rooms: 12, items: 24, actors: 8, objects: 20, rules: 200, talks: 24, endings: 8, flags: 48, counters: 8, own: 40, parts: 24 }
export const VERBS: [Verb, string][] = [
  ['look', 'Look at'], ['take', 'Pick up'], ['use', 'Use'], ['talk', 'Talk to'], ['open', 'Open'], ['close', 'Close'], ['give', 'Give'], ['push', 'Push'], ['pull', 'Pull'], ['walk', 'Walk to'],
]
export const SOUNDS = ['step', 'pick up', 'door', 'machine', 'good', 'bad']
export const FACES: [Face, string][] = [['right', 'right'], ['left', 'left'], ['front', 'to the front']]
type Kind = 'item' | 'object' | 'person' | 'flag' | 'counter' | 'room' | 'talk' | 'ending' | ''
export const TESTS: [string, string, Kind][] = [
  ['has', 'the player has', 'item'], ['lacks', 'the player does not have', 'item'], ['placed', 'still lies in its room:', 'item'],
  ['state', 'is in the state', 'object'], ['not_state', 'is not in the state', 'object'], ['flag', 'this has happened:', 'flag'], ['not_flag', 'this has not happened:', 'flag'],
  ['least', 'is at least', 'counter'], ['below', 'is below', 'counter'], ['visited', 'the player has been in', 'room'], ['here', 'is there:', 'person'], ['away', 'is not there:', 'person'],
]
export const DEEDS: [string, string, Kind][] = [
  ['say', 'Say', 'person'], ['take', 'Give the player', 'item'], ['lose', 'Take away', 'item'], ['place', 'Put back into its room', 'item'], ['state', 'Change', 'object'],
  ['flag', 'Remember', 'flag'], ['clear', 'Forget', 'flag'], ['add', 'Count', 'counter'], ['show', 'Let appear', 'person'], ['hide', 'Let disappear', 'person'],
  ['talk', 'Begin the conversation', 'talk'], ['go', 'Go to the room', 'room'], ['walk', 'Walk to a place', ''], ['wait', 'Wait', ''], ['sound', 'Play the sound', ''], ['end', 'End the game with', 'ending'],
]
export const LAST = ['talk', 'go', 'end'] // nothing can happen after these

// ------------------------------------------------------------------ names
export const words = (id: string) => { const t = id.replaceAll('_', ' '); return t.charAt(0).toUpperCase() + t.slice(1) }
export const objects = (w: World) => w.rooms.flatMap((r) => r.objects)
export const things = (w: World): (Item | Thing | Person)[] => [...w.items, ...objects(w), ...w.actors]
export function nameOf(w: World, id: string): string {
  return [...w.rooms, ...things(w)].find((x) => x.id === id)?.name ?? w.endings.find((x) => x.id === id)?.title ?? (id ? words(id) : '…')
}
export const roomOf = (w: World, id: string): Room | undefined =>
  w.rooms.find((r) => r.objects.some((o) => o.id === id)) ?? w.rooms.find((r) => r.id === ([...w.items, ...w.actors].find((x) => x.id === id)?.room))
const taken = (w: World) => new Set([...w.rooms, ...things(w), ...w.talks, ...w.endings].map((x) => x.id).concat(w.flags, w.counters))
/** An id nobody has yet, made from a name. */
export function freshId(w: World, name: string, also: Iterable<string> = []): string {
  const all = new Set([...taken(w), ...also])
  const stem = (name.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '_').replace(/^[^a-z]+|_+$/g, '') || 'thing').slice(0, 20).replace(/_+$/, '')
  for (let n = 1; ; n++) { const id = n === 1 ? stem : `${stem}_${n}`; if (!all.has(id)) return id }
}
/** What a condition or an effect can be about. */
export function among(w: World, kind: Kind): [string, string][] {
  const rooms = (id: string) => w.rooms.length > 1 ? ` (${roomOf(w, id)?.name ?? 'nowhere'})` : ''
  if (kind === 'item') return w.items.map((x) => [x.id, x.name])
  if (kind === 'object') return objects(w).map((x) => [x.id, x.name + rooms(x.id)])
  if (kind === 'person') return w.actors.map((x) => [x.id, x.name])
  if (kind === 'flag') return w.flags.map((x) => [x, words(x)])
  if (kind === 'counter') return w.counters.map((x) => [x, words(x)])
  if (kind === 'room') return w.rooms.map((x) => [x.id, x.name])
  if (kind === 'talk') return w.talks.map((x) => [x.id, words(x.id)])
  if (kind === 'ending') return w.endings.map((x) => [x.id, x.title])
  return []
}
const kindOf = (list: [string, string, Kind][], k: string) => list.find(([x]) => x === k)?.[2] ?? ''
export const testKind = (t: Test) => kindOf(TESTS, t.test)
export const deedKind = (d: Deed) => kindOf(DEEDS, d.do)
export const statesOf = (w: World, id: string): [string, string][] => [...Object.keys(objects(w).find((o) => o.id === id)?.states ?? {}).map((s): [string, string] => [s, words(s)]), ['gone', 'Gone']]

// ------------------------------------------------------------------ in plain language
export function sayTest(w: World, t: Test): string {
  const n = nameOf(w, t.what)
  switch (t.test) {
    case 'has': return `the player has the ${n}`
    case 'lacks': return `the player does not have the ${n}`
    case 'placed': return `the ${n} still lies in its room`
    case 'state': return `the ${n} is “${words(String(t.value))}”`
    case 'not_state': return `the ${n} is not “${words(String(t.value))}”`
    case 'flag': return `“${n}” has happened`
    case 'not_flag': return `“${n}” has not happened`
    case 'least': return `“${n}” is at least ${t.value}`
    case 'below': return `“${n}” is below ${t.value}`
    case 'visited': return `the player has been in “${n}”`
    case 'here': return `${n} is there`
    default: return `${n} is not there`
  }
}
const short = (s: string) => { const t = s.replaceAll('\n', ' '); return t.length > 70 ? `${t.slice(0, 67)}…` : t }
export function sayDeed(w: World, d: Deed): string {
  const n = nameOf(w, d.what)
  switch (d.do) {
    case 'say': return `${d.what ? `${n} says` : 'say'} “${short(d.text)}”`
    case 'take': return `give the player the ${n}`
    case 'lose': return `take the ${n} away`
    case 'place': return `put the ${n} back into its room`
    case 'state': return d.value === 'gone' ? `let the ${n} disappear` : `change the ${n} to “${words(String(d.value))}”`
    case 'flag': return `remember “${n}”`
    case 'clear': return `forget “${n}”`
    case 'add': return Number(d.value) < 0 ? `take ${-Number(d.value)} from “${n}”` : `add ${d.value} to “${n}”`
    case 'show': return `let ${n} appear`
    case 'hide': return `let ${n} disappear`
    case 'talk': return `begin the conversation “${n}”`
    case 'go': return `go to “${n}”`
    case 'walk': return 'walk to a place'
    case 'wait': return `wait ${Number(d.value) / 10} seconds`
    case 'sound': return `play the sound “${d.value}”`
    default: return `end the game with “${n}”`
  }
}
const joined = (many: string[], link: string) => many.length < 2 ? many.join('') : `${many.slice(0, -1).join(', ')} ${link} ${many[many.length - 1]}`
export function sayAction(w: World, r: Pick<Rule, 'verb' | 'what' | 'other'>): string {
  const verb = VERBS.find(([v]) => v === r.verb)![1]
  return `${verb} ${nameOf(w, r.what)}${r.other ? ` ${r.verb === 'give' ? 'to' : 'with'} ${nameOf(w, r.other)}` : ''}`
}
export const sayWhen = (w: World, when: Test[]) => when.length ? `If ${joined(when.map((t) => sayTest(w, t)), 'and')}` : ''
/** "If the player has the Pass: change the Door to “Open”, then say “…”. Only once. Otherwise say “…”." */
export function sayRule(w: World, r: Rule, otherwise = ''): string {
  const then = r.then.map((d) => sayDeed(w, d)).join(', then ')
  const first = r.when.length ? `${sayWhen(w, r.when)}: ${then}.` : `${then.charAt(0).toUpperCase()}${then.slice(1)}.`
  return `${first}${r.once ? ' Only once.' : ''}${otherwise ? ` Otherwise say “${short(otherwise)}”.` : ''}`
}
/** The line a player gets when no rule for this action fits. */
export function fallback(w: World, n: number): string {
  const r = w.rules[n]
  if (!r.other) return things(w).find((x) => x.id === r.what)?.replies[r.verb] ?? ''
  const last = lineRule(w, n)
  return last < 0 ? '' : w.rules[last].then[0].text
}
const lineRule = (w: World, n: number) => w.rules.findIndex((x, i) => i > n && x.verb === w.rules[n].verb && x.what === w.rules[n].what && x.other === w.rules[n].other
  && !x.when.length && !x.once && x.then.length === 1 && x.then[0].do === 'say')
/** Whether this rule is only the line for everything else of an earlier one, and shown there. */
export const isFallback = (w: World, n: number) => w.rules.some((r, i) => i < n && r.other !== '' && lineRule(w, i) === n)
export function withFallback(w: World, n: number, text: string): World {
  const r = w.rules[n]
  if (!r.other) return putThing(w, r.what, (x) => ({ ...x, replies: without(x.replies, r.verb, text) }))
  const at = lineRule(w, n)
  if (at >= 0) return { ...w, rules: text ? w.rules.map((x, i) => i === at ? { ...x, then: [{ ...x.then[0], text }] } : x) : w.rules.filter((_, i) => i !== at) }
  if (!text) return w
  let end = n
  w.rules.forEach((x, i) => { if (x.verb === r.verb && x.what === r.what && x.other === r.other) end = Math.max(end, i) })
  return { ...w, rules: [...w.rules.slice(0, end + 1), { ...newRule(r.what, r.verb), other: r.other, then: [newDeed('say', '', text)] }, ...w.rules.slice(end + 1)] }
}
export function without<T extends string>(all: Partial<Record<T, string>>, key: T, text: string): Partial<Record<T, string>> {
  const out = { ...all }
  if (text) out[key] = text
  else delete out[key]
  return out
}

// ------------------------------------------------------------------ new parts
export const newDeed = (kind: string, what = '', text = ''): Deed =>
  ({ do: kind, what, value: kind === 'add' ? 1 : kind === 'wait' ? 10 : kind === 'sound' ? 'good' : '', text, at: null, face: null })
/** The first thing it could be about is filled in, so a new line is never half empty. */
export function deedFor(w: World, kind: string, room?: Room): Deed {
  const d = newDeed(kind)
  const what = kind === 'say' ? '' : among(w, kindOf(DEEDS, kind))[0]?.[0] ?? ''
  if (kind === 'say') d.text = 'Write what is said.'
  if (kind === 'state') d.value = statesOf(w, what)[0]?.[0] ?? ''
  const there = kind === 'go' ? w.rooms.find((r) => r.id === what) : kind === 'walk' ? room ?? w.rooms[0] : undefined
  if (there) { d.at = firstStep(there); d.face = 'front' }
  return { ...d, what }
}
export function testFor(w: World, kind: string): Test {
  const what = among(w, kindOf(TESTS, kind))[0]?.[0] ?? ''
  return { test: kind, what, value: kind.endsWith('state') ? statesOf(w, what)[0]?.[0] ?? '' : kind === 'least' || kind === 'below' ? 1 : '' }
}
export const newRule = (what: string, verb: Verb = 'use'): Rule => ({ verb, what, other: '', when: [], then: [newDeed('say', '', 'Write what is said.')], once: false })
const plainWall = () => ['('.repeat(WIDE), '&'.repeat(WIDE), '&'.repeat(WIDE), '&'.repeat(WIDE), ')'.repeat(WIDE), '/'.repeat(WIDE), '/'.repeat(WIDE), '/'.repeat(WIDE)]
export function addRoom(w: World, like?: Room): { world: World; id: string } {
  const name = `Room ${w.rooms.length + 1}`, id = freshId(w, name)
  const room: Room = {
    id, name, colors: like?.colors ?? [9, 8], blocks: like ? [...like.blocks] : plainWall(), floor: like ? [...like.floor] : Array.from({ length: FLOOR }, (_, y) => (y < 6 ? '.' : '#').repeat(WIDE)),
    decor: [], objects: [], enter: [],
  }
  return { world: { ...w, rooms: [...w.rooms, room] }, id }
}
export const firstStep = (r: Room): Step => {
  for (let y = 7; y < FLOOR + 7; y++) for (let k = 0; k < WIDE; k++) { const x = (9 + k) % WIDE; if (r.floor[y % FLOOR][x] !== '.') return [x, y % FLOOR] }
  return [9, 9]
}
/** Where one stands in front of something: the highest floor below it, near its middle. */
export function standFor(r: Room, at: Step, size: Step): Place {
  const mid = Math.min(WIDE - 1, at[0] + Math.floor((size[0] - 1) / 2)), from = Math.max(0, (at[1] + size[1]) * 2 - 4)
  let best: Step | null = null, far = 99
  for (let y = 0; y < FLOOR; y++) for (let x = 0; x < WIDE; x++) {
    const d = Math.abs(x - mid) + (y < from ? 3 : 1) * Math.abs(y - from)
    if (r.floor[y][x] !== '.' && d < far) { far = d; best = [x, y] }
  }
  return { at: best ?? firstStep(r), face: 'front' }
}
const plain = (id: string, name: string): Named => ({ id, name, look: '', replies: {}, default: 'look' })
export function addObject(w: World, room: string, name: string, art: string, at: Step, size: Step): { world: World; id: string } {
  const id = freshId(w, name), r = w.rooms.find((x) => x.id === room)!
  const spot: Step = [Math.min(at[0], WIDE - size[0]), Math.min(at[1], HIGH - size[1])]
  const o: Thing = { ...plain(id, name.slice(0, 16)), at: spot, size, states: { normal: art }, state: 'normal', stand: standFor(r, spot, size), to: '', arrive: null, when: [], blocked: '' }
  return { world: putRoom(w, room, { objects: [...r.objects, o] }), id }
}
export function addItem(w: World, room: string, name: string, art: string, at: Step): { world: World; id: string } {
  const id = freshId(w, name), r = w.rooms.find((x) => x.id === room)
  const i: Item = { ...plain(id, name.slice(0, 11)), default: 'take', room, at, art, stand: r ? standFor(r, at, [1, 1]) : null, takes: true, alone: false, carried: false }
  return { world: { ...w, items: [...w.items, i] }, id }
}
export function addPerson(w: World, room: string, name: string, at?: Step): { world: World; id: string } {
  const id = freshId(w, name), r = w.rooms.find((x) => x.id === room)!
  const look = [['long', 'trousers', 10, 6], ['cap', 'trousers', 6, 11], ['hat', 'coat', 2, 9], ['bald', 'trousers', 5, 11]][w.actors.length % 4] as [string, string, number, number]
  const a: Person = {
    ...plain(id, name.slice(0, 16)), default: 'talk', room, place: { at: at ?? firstStep(r), face: 'front' }, present: true, stand: null, talk: '', hair: look[0], body: look[1], top: look[2], bottom: look[3],
  }
  return { world: { ...w, actors: [...w.actors, a] }, id }
}
/** A conversation with an answer that ends it. It is given to the person, if there is one. */
export function addTalk(w: World, person = ''): { world: World; id: string } {
  const id = freshId(w, person ? `${person.slice(0, 15)}_talk` : 'talk')
  const talk: Talk = { id, nodes: [{ id: 'hello', who: person, say: 'Hello.', choices: [{ say: 'Goodbye.', when: [], then: [], to: '', once: false }] }] }
  return { world: { ...w, talks: [...w.talks, talk], actors: w.actors.map((a) => a.id === person ? { ...a, talk: id } : a) }, id }
}
export function addPart(t: Talk): { talk: Talk; id: string } {
  let n = t.nodes.length + 1
  while (t.nodes.some((x) => x.id === `part_${n}`)) n++
  const part: Part = { id: `part_${n}`, who: t.nodes[0].who, say: 'Write what is said.', choices: [{ say: 'Goodbye.', when: [], then: [], to: '', once: false }] }
  return { talk: { ...t, nodes: [...t.nodes, part] }, id: part.id }
}

// ------------------------------------------------------------------ changing one part
export const putRoom = (w: World, id: string, v: Partial<Room>): World => ({ ...w, rooms: w.rooms.map((r) => r.id === id ? { ...r, ...v } : r) })
export function putThing<T extends Named>(w: World, id: string, f: (x: T) => T): World {
  const one = <X extends Named>(many: X[]) => many.some((x) => x.id === id) ? many.map((x) => x.id === id ? f(x as unknown as T) as unknown as X : x) : many
  return { ...w, items: one(w.items), actors: one(w.actors), rooms: w.rooms.map((r) => r.objects.some((o) => o.id === id) ? { ...r, objects: one(r.objects) } : r) }
}
const put = (row: string, x: number, c: string) => row.slice(0, x) + c + row.slice(x + 1)
export function paint(w: World, room: string, layer: 'blocks' | 'floor', cells: Step[], c: string): World {
  const r = w.rooms.find((x) => x.id === room)
  if (!r) return w
  const rows = [...r[layer]]
  let same = true
  for (const [x, y] of cells) if (rows[y]?.[x] !== undefined && rows[y][x] !== c) { rows[y] = put(rows[y], x, c); same = false }
  return same ? w : putRoom(w, room, { [layer]: rows })
}
/** A thing moved by blocks. Where one stands goes along, as long as there is floor. */
export function moveThing(w: World, id: string, to: Step): World {
  const r = roomOf(w, id), p = w.actors.find((a) => a.id === id)
  if (!r) return w
  if (p) return r.floor[to[1]]?.[to[0]] ? putThing<Person>(w, id, (a) => ({ ...a, place: { ...a.place, at: to } })) : w
  return putThing<Item | Thing>(w, id, (x) => {
    const size: Step = 'size' in x ? x.size : [1, 1]
    const at: Step = [Math.max(0, Math.min(WIDE - size[0], to[0])), Math.max(0, Math.min(HIGH - size[1], to[1]))]
    if (at[0] === x.at[0] && at[1] === x.at[1]) return x
    const s = x.stand, next: Step | null = s && [s.at[0] + at[0] - x.at[0], s.at[1] + (at[1] - x.at[1]) * 2]
    const good = next && (r.floor[next[1]]?.[next[0]] ?? '.') !== '.'
    return { ...x, at, stand: s && (good ? { ...s, at: next } : { ...standFor(r, at, size), face: s.face }) }
  })
}

// ------------------------------------------------------------------ ways between rooms
export interface Way { from: string; by: string; to: string; broken: boolean; oneWay: boolean; closed: boolean }
export function ways(w: World): Way[] {
  const rules = w.rules.flatMap((r) => r.then.filter((d) => d.do === 'go').map((d) => ({ from: roomOf(w, r.what)?.id ?? roomOf(w, r.other)?.id ?? '', by: r.what, to: d.what, closed: true }))).filter((x) => x.from)
  const talks = w.actors.flatMap((a) => (w.talks.find((t) => t.id === a.talk)?.nodes ?? []).flatMap((n) => n.choices.flatMap((c) => c.then.filter((d) => d.do === 'go').map((d) => ({ from: a.room, by: a.id, to: d.what, closed: true })))))
  const doors = w.rooms.flatMap((r) => r.objects.filter((o) => o.to).map((o) => ({ from: r.id, by: o.id, to: o.to, closed: o.when.length > 0 })))
  const all = [...doors, ...rules, ...talks]
  return all.map((x) => ({ ...x, broken: !w.rooms.some((r) => r.id === x.to), oneWay: !all.some((y) => y.from === x.to && y.to === x.from) }))
}
const DOOR: Step = [2, 3]
function door(w: World, room: string, to: string): { world: World; id: string } {
  const r = w.rooms.find((x) => x.id === room)!
  const free = (x: number) => !r.objects.some((o) => x < o.at[0] + o.size[0] && x + 2 > o.at[0] && o.at[1] < 4 && o.at[1] + o.size[1] > 1)
  const x = [2, 16, 9, 5, 12, 0, 18, 7, 14].find(free) ?? 9
  const made = addObject(w, room, nameOf(w, to), 'door open', [x, 1], DOOR)
  return { world: putThing<Thing>(made.world, made.id, (o) => ({ ...o, to, default: 'walk' })), id: made.id }
}
/** A door from one room to another, and one back. Both can be changed like any other thing. */
export function link(w: World, a: string, b: string, back: boolean): World {
  const one = door(w, a, b)
  let out = one.world
  const room = (id: string) => out.rooms.find((r) => r.id === id)!
  if (!back) return putThing<Thing>(out, one.id, (o) => ({ ...o, arrive: { at: firstStep(room(b)), face: 'front' } }))
  const two = door(out, b, a)
  out = two.world
  const stand = (id: string) => ({ at: objects(out).find((o) => o.id === id)!.stand!.at, face: 'front' as Face })
  const [here, there] = [stand(one.id), stand(two.id)]
  out = putThing<Thing>(out, one.id, (o) => ({ ...o, arrive: there }))
  return putThing<Thing>(out, two.id, (o) => ({ ...o, arrive: here }))
}
/** Rooms in columns: how many ways away from the start they are. Rooms nobody can reach come last. */
export function columns(w: World): string[][] {
  const all = ways(w), seen = new Set([w.room])
  const out = [[w.room]]
  for (;;) {
    const next = [...new Set(all.filter((x) => out[out.length - 1].includes(x.from) && !x.broken && !seen.has(x.to)).map((x) => x.to))]
    if (!next.length) break
    next.forEach((x) => seen.add(x))
    out.push(next)
  }
  const rest = w.rooms.map((r) => r.id).filter((x) => !seen.has(x))
  return rest.length ? [...out, rest] : out
}

// ------------------------------------------------------------------ where something is used, taking it out, copying
type Lists = { when?: Test[]; then?: Deed[] }
const names = (x: Lists, id: string) => (x.when ?? []).some((t) => t.what === id) || (x.then ?? []).some((d) => d.what === id)
/** Every place that needs this part, in words. */
export function uses(w: World, id: string): string[] {
  const out: string[] = []
  if (w.room === id) out.push('The game begins there')
  for (const r of w.rooms) {
    for (const o of r.objects) {
      if (o.to === id) out.push(`${o.name} in “${r.name}” leads there`)
      if (names(o, id)) out.push(`${o.name} in “${r.name}” is only open when it is right`)
    }
    for (const e of r.enter) if (names(e, id)) out.push(`Coming into “${r.name}”: ${sayRule(w, e)}`)
  }
  for (const i of w.items) if (i.room === id) out.push(`${i.name} lies there`)
  for (const a of w.actors) {
    if (a.room === id) out.push(`${a.name} is there`)
    if (a.talk === id) out.push(`${a.name} has this conversation`)
  }
  for (const r of w.rules) if (r.what === id || r.other === id || names(r, id)) out.push(`${sayAction(w, r)}: ${sayRule(w, r)}`)
  for (const t of w.talks) for (const n of t.nodes) {
    if (n.who === id) out.push(`Says “${short(n.say)}”`)
    for (const c of n.choices) if (names(c, id)) out.push(`The answer “${c.say}”`)
  }
  for (const h of w.hints) if (names(h, id)) out.push(`The hint “${short(h.lines[0])}”`)
  return out
}
/** The same world with every mention of an id changed. The names of the parts of a conversation are only its own, and stay. */
function mapped(w: World, map: Record<string, string>): World {
  const m = (id: string) => Object.hasOwn(map, id) ? map[id] : id
  const lists = <T extends Lists>(x: T): T => ({ ...x, ...(x.when && { when: x.when.map((t) => ({ ...t, what: m(t.what) })) }), ...(x.then && { then: x.then.map((d) => ({ ...d, what: m(d.what) })) }) })
  return {
    ...w, room: m(w.room), rooms: w.rooms.map((r) => ({ ...r, objects: r.objects.map((o) => ({ ...lists(o), to: m(o.to) })), enter: r.enter.map(lists) })),
    items: w.items.map((i) => ({ ...i, room: m(i.room) })), actors: w.actors.map((a) => ({ ...a, room: m(a.room), talk: m(a.talk) })),
    rules: w.rules.map((r) => ({ ...lists(r), what: m(r.what), other: m(r.other) })), talks: w.talks.map((t) => ({ ...t, nodes: t.nodes.map((n) => ({ ...n, who: m(n.who), choices: n.choices.map(lists) })) })),
    hints: w.hints.map(lists),
  }
}
/** Takes out what can only be about this part: rules, answers and hints that ask for it, and single effects on it. */
function forgotten(w: World, id: string): World {
  const asks = (x: Lists) => (x.when ?? []).some((t) => t.what === id)
  const rest = <T extends { then: Deed[] }>(x: T): T => ({ ...x, then: x.then.filter((d) => d.what !== id) })
  const rules = (many: Rule[]) => many.filter((r) => r.what !== id && r.other !== id && !asks(r)).map(rest).filter((r) => r.then.length)
  return {
    ...w, rules: rules(w.rules), hints: w.hints.filter((h) => !asks(h)),
    rooms: w.rooms.map((r) => ({
      ...r, enter: rules(r.enter), objects: r.objects.map((o) => o.to === id ? { ...o, to: '', arrive: null, when: [], blocked: '' } : asks(o) ? { ...o, when: o.when.filter((t) => t.what !== id) } : o),
    })),
    talks: w.talks.map((t) => ({ ...t, nodes: t.nodes.map((n) => ({ ...n, who: n.who === id ? '' : n.who, choices: n.choices.filter((c) => !asks(c)).map(rest) })) })),
    actors: w.actors.map((a) => a.talk === id ? { ...a, talk: '' } : a),
  }
}
/** Takes a part out. ``instead``: something of the same kind that gets everything it was used for. */
export function remove(w: World, id: string, instead = ''): World {
  const room = w.rooms.find((r) => r.id === id)
  let out = w
  if (room) {
    if (w.rooms.length === 1) return w
    for (const o of room.objects) out = remove(out, o.id)
    if (instead) {
      const there = w.rooms.find((r) => r.id === instead)!
      // a door that would lead into its own room is no way any more
      out = mapped({ ...out, rooms: out.rooms.filter((r) => r.id !== id) }, { [id]: instead })
      const step = firstStep(there), ok = (at: Step) => there.floor[at[1]][at[0]] !== '.'
      const fit = (p: Place | null): Place | null => p && (ok(p.at) ? p : { ...p, at: step })
      out = {
        ...out, place: out.room === instead ? fit(out.place)! : out.place, actors: out.actors.map((a) => a.room === instead ? { ...a, place: fit(a.place)!, stand: fit(a.stand) } : a),
        items: out.items.map((i) => i.room === instead ? { ...i, stand: fit(i.stand) } : i),
        rooms: out.rooms.map((r) => ({ ...r, objects: r.objects.map((o) => o.to !== instead ? o : r.id === instead ? { ...o, to: '', arrive: null, when: [], blocked: '' } : { ...o, arrive: fit(o.arrive) }) })),
      }
      return moveSteps(out, instead, fit)
    }
    for (const a of w.actors) if (a.room === id) out = remove(out, a.id)
    out = forgotten({ ...out, rooms: out.rooms.filter((r) => r.id !== id), items: out.items.map((i) => i.room === id ? { ...i, room: '' } : i) }, id)
    return out.room === id ? { ...out, room: out.rooms[0].id, place: { at: firstStep(out.rooms[0]), face: 'front' } } : out
  }
  const gone = <T extends { id: string }>(many: T[]) => many.filter((x) => x.id !== id)
  if (instead) out = mapped(out, { [id]: instead })
  out = {
    ...out, items: gone(out.items), actors: gone(out.actors), talks: gone(out.talks), endings: out.endings.length > 1 ? gone(out.endings) : out.endings,
    flags: out.flags.filter((f) => f !== id), counters: out.counters.filter((f) => f !== id), rooms: out.rooms.map((r) => ({ ...r, objects: gone(r.objects) })),
  }
  return out.endings.some((e) => e.id === id) ? w : instead ? out : forgotten(out, id)
}
function moveSteps(w: World, room: string, fit: (p: Place | null) => Place | null): World {
  const then = (many: Deed[]) => many.map((d) => d.do === 'go' && d.what === room && d.at ? { ...d, at: fit({ at: d.at, face: 'front' })!.at } : d)
  return { ...w, rules: w.rules.map((r) => ({ ...r, then: then(r.then) })), talks: w.talks.map((t) => ({ ...t, nodes: t.nodes.map((n) => ({ ...n, choices: n.choices.map((c) => ({ ...c, then: then(c.then) })) })) })) }
}
/** A copy of a room: its things and the rules about them get ids of their own. Things to carry and people stay where they are. */
export function copyRoom(w: World, id: string): { world: World; id: string } {
  const from = w.rooms.find((r) => r.id === id)!
  const map: Record<string, string> = {}
  for (const x of [from, ...from.objects]) map[x.id] = freshId(w, x.id.replace(/_\d+$/, ''), Object.values(map))
  const about = w.rules.filter((r) => (r.what in map || r.other in map))
  const part = mapped({ ...w, rooms: [from], rules: about, items: [], actors: [], talks: [], hints: [] }, map)
  const room: Room = { ...part.rooms[0], id: map[id], name: `${from.name.slice(0, 19)} copy`, objects: part.rooms[0].objects.map((o) => ({ ...o, id: map[o.id] })) }
  // rules that send somebody into the old room still do that
  const rules = part.rules.map((r) => ({ ...r, then: r.then.map((d) => d.do === 'go' && d.what === map[id] ? { ...d, what: id } : d) }))
  return { world: { ...w, rooms: [...w.rooms, room], rules: [...w.rules, ...rules] }, id: map[id] }
}

/** Events, counters and conversations have no other name than their id, so a new name changes it everywhere. */
export function rename(w: World, id: string, name: string): World {
  const next = freshId({ ...w, flags: w.flags.filter((f) => f !== id), counters: w.counters.filter((c) => c !== id), talks: w.talks.filter((t) => t.id !== id) }, name)
  if (next === id) return w
  const m = mapped(w, { [id]: next }), own = (many: string[]) => many.map((x) => x === id ? next : x)
  return { ...m, flags: own(m.flags), counters: own(m.counters), talks: m.talks.map((t) => t.id === id ? { ...t, id: next } : t) }
}
/** A state of a thing with a new name, also where rules ask for it or change to it. */
export function renameState(w: World, id: string, old: string, name: string): World {
  const thing = objects(w).find((o) => o.id === id)!
  const stem = name.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^[^a-z]+|_+$/g, '').slice(0, 24)
  if (!stem || stem === old || stem === 'gone' || stem in thing.states) return w
  const v = <T extends { what: string; value: string | number }>(x: T): T => x.what === id && x.value === old ? { ...x, value: stem } : x
  const lists = <T extends Lists>(x: T): T => ({ ...x, ...(x.when && { when: x.when.map((t) => t.test.endsWith('state') ? v(t) : t) }), ...(x.then && { then: x.then.map((d) => d.do === 'state' ? v(d) : d) }) })
  return {
    ...w, rules: w.rules.map(lists), hints: w.hints.map(lists), talks: w.talks.map((t) => ({ ...t, nodes: t.nodes.map((n) => ({ ...n, choices: n.choices.map(lists) })) })),
    rooms: w.rooms.map((r) => ({
      ...r, enter: r.enter.map(lists),
      objects: r.objects.map(lists).map((o) => o.id === id ? { ...o, state: o.state === old ? stem : o.state, states: Object.fromEntries(Object.entries(o.states).map(([k, x]) => [k === old ? stem : k, x])) } : o),
    })),
  }
}
export const copyRule = (w: World, n: number): World => ({ ...w, rules: [...w.rules.slice(0, n + 1), structuredClone(w.rules[n]), ...w.rules.slice(n + 1)] })
/** Of two rules for the same action the first one that fits wins, so their order counts. Rules for other actions stay where they are. */
export function moveRule(w: World, n: number, by: 1 | -1): World {
  const r = w.rules[n], same = (x?: Rule) => x && x.verb === r.verb && x.what === r.what && x.other === r.other
  let k = n + by
  while (w.rules[k] && !same(w.rules[k])) k += by
  if (!w.rules[k]) return w
  return { ...w, rules: w.rules.map((x, i) => i === n ? w.rules[k] : i === k ? r : x) }
}

// ------------------------------------------------------------------ what depends on what
export interface Clue { id: string; name: string; from: string[]; needs: string[] }
/** Things to carry, states and events that something asks for: where they come from, and what needs them. */
export function clues(w: World): Clue[] {
  const from = new Map<string, string[]>(), needs = new Map<string, string[]>()
  const add = (m: Map<string, string[]>, k: string, text: string) => { const l = m.get(k) ?? []; if (!l.includes(text)) m.set(k, [...l, text]) }
  const key = (kind: string, what: string, value: unknown) => kind === 'state' ? `${what}=${value}` : what
  const read = (x: Lists, text: string) => {
    for (const t of x.when ?? []) if (['has', 'state', 'flag', 'least', 'here'].includes(t.test)) add(needs, key(t.test, t.what, t.value), text)
    for (const d of x.then ?? []) if (['take', 'state', 'flag', 'add', 'show'].includes(d.do)) add(from, key(d.do, d.what, d.value), text)
  }
  for (const i of w.items) {
    if (i.carried) add(from, i.id, 'carried from the beginning')
    if (i.room && i.takes) add(from, i.id, `picking it up in “${nameOf(w, i.room)}”`)
  }
  for (const r of w.rules) {
    read(r, sayAction(w, r))
    if (r.then.some((d) => !['say', 'sound', 'wait', 'walk'].includes(d.do))) for (const x of [r.what, r.other]) if (w.items.some((i) => i.id === x)) add(needs, x, sayAction(w, r))
  }
  for (const r of w.rooms) {
    for (const o of r.objects) read({ when: o.when }, `going through ${o.name} in “${r.name}”`)
    for (const e of r.enter) read(e, `coming into “${r.name}”`)
  }
  for (const t of w.talks) for (const n of t.nodes) for (const c of n.choices) read(c, `the answer “${c.say}”`)
  const label = (k: string) => { const [id, state] = k.split('='); return state ? `${nameOf(w, id)}: ${words(state)}` : nameOf(w, id) }
  return [...new Set([...from.keys(), ...needs.keys()])].filter((k) => needs.has(k) || w.items.some((i) => i.id === k)).map((k) => ({ id: k, name: label(k), from: from.get(k) ?? [], needs: needs.get(k) ?? [] }))
}

/** The part of the editor a fault is about, from the place in the data the server names. */
export interface Spot { tab: 'map' | 'room' | 'rules' | 'talks' | 'story'; id?: string; n?: number }
export function spotOf(w: World, where: string): Spot {
  const [kind, id, sub, thing] = where.split('.')
  if (kind === 'rooms' && id) return sub === 'enter' ? { tab: 'rules', id } : { tab: 'room', id: sub === 'objects' ? thing : id }
  if (kind === 'items' || kind === 'actors') return { tab: 'room', id }
  if (kind === 'rules') return id === undefined ? { tab: 'rules' } : { tab: 'rules', n: Number(id) }
  if (kind === 'talks') return { tab: 'talks', id }
  if (kind === 'rooms') return { tab: 'map' }
  if (things(w).some((x) => x.id === where)) return { tab: 'room', id: where }
  return { tab: 'story' }
}

// ------------------------------------------------------------------ steps back and forward
export interface History { past: World[]; now: World; future: World[]; mark: string }
export const begin = (now: World): History => ({ past: [], now, future: [], mark: '' })
/** ``mark``: steps with the same one, like the letters of a word or the dots of a stroke, are undone together. */
export function step(h: History, now: World, mark = ''): History {
  if (now === h.now) return h
  return { past: mark && mark === h.mark ? h.past : [...h.past.slice(-99), h.now], now, future: [], mark }
}
export const undo = (h: History): History => h.past.length ? { past: h.past.slice(0, -1), now: h.past[h.past.length - 1], future: [h.now, ...h.future], mark: '' } : h
export const redo = (h: History): History => h.future.length ? { past: [...h.past, h.now], now: h.future[0], future: h.future.slice(1), mark: '' } : h

// ------------------------------------------------------------------ choosing among suggested changes
/** Turning one change on takes along what it needs; turning it off drops what needs it. */
export function toggled(changes: { n: number; needs: number[] }[], on: number[], n: number): number[] {
  const out = new Set(on)
  if (out.has(n)) {
    out.delete(n)
    for (let more = true; more;) { more = false; for (const c of changes) if (out.has(c.n) && c.needs.some((k) => !out.has(k))) { out.delete(c.n); more = true } }
  } else {
    const add = (k: number) => { if (!out.has(k)) { out.add(k); changes.find((c) => c.n === k)?.needs.forEach(add) } }
    add(n)
  }
  return [...out].sort((a, b) => a - b)
}
