import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import * as A from '../src/services/adventure.ts'
import { convert, emptyOwn, freeLetter, over, ownFrom, pictures, roomBlocks } from '../src/services/roomPicture.ts'
import type { Kit } from '../src/services/roomPicture.ts'

/** The example as the server gives it: with every field. */
const raw = JSON.parse(readFileSync(new URL('../../backend/app/gamestudio/engines/adventure/example.json', import.meta.url), 'utf8')).world
const t = (x: any): A.Test => ({ value: '', ...x }), d = (x: any): A.Deed => ({ what: '', value: '', text: '', at: null, face: null, ...x })
const lists = (x: any) => ({ ...x, when: (x.when ?? []).map(t), then: (x.then ?? []).map(d), once: !!x.once })
const named = (x: any) => ({ look: '', replies: {}, default: 'look', stand: null, ...x })
const world: A.World = {
  intro: '', lines: {}, own: [], ...raw,
  rooms: raw.rooms.map((r: any) => ({ ...r, enter: r.enter.map((e: any) => ({ verb: 'use', what: '', other: '', ...lists(e) })), objects: r.objects.map((o: any) => ({ size: [1, 1], states: { normal: '' }, state: 'normal', to: '', arrive: null, blocked: '', ...named(o), when: (o.when ?? []).map(t) })) })),
  items: raw.items.map((i: any) => ({ room: '', at: [0, 0], takes: true, alone: false, carried: false, ...named(i) })), actors: raw.actors.map((a: any) => ({ present: true, talk: '', ...named(a) })),
  rules: raw.rules.map((r: any) => ({ other: '', ...lists(r) })), endings: raw.endings.map((e: any) => ({ good: true, ...e })), hints: raw.hints.map((h: any) => ({ ...h, when: (h.when ?? []).map(t) })),
  talks: raw.talks.map((x: any) => ({ ...x, nodes: x.nodes.map((n: any) => ({ choices: [], ...n, ...(n.choices && { choices: n.choices.map((c: any) => ({ to: '', ...lists(c) })) }) })) })),
}
const frozen = JSON.stringify(world)
const ids = (w: A.World) => [...w.rooms, ...A.things(w), ...w.talks, ...w.endings].map((x) => x.id).concat(w.flags, w.counters)
/** Every id something points to. */
const mentions = (w: A.World) => {
  const f = (x: any): string[] => [...(x.when ?? []), ...(x.then ?? [])].map((y: any) => y.what)
  return [w.room, ...w.rooms.flatMap((r) => [...r.enter.flatMap(f), ...r.objects.flatMap((o) => [o.to, ...f(o)])]), ...w.items.map((i) => i.room), ...w.actors.flatMap((a) => [a.room, a.talk]),
    ...w.rules.flatMap((r) => [r.what, r.other, ...f(r)]), ...w.talks.flatMap((x) => x.nodes.flatMap((n) => [n.who, ...n.choices.flatMap(f)])), ...w.hints.flatMap(f)].filter(Boolean)
}
const whole = (w: A.World) => { const all = ids(w); assert.equal(new Set(all).size, all.length); assert.deepEqual(mentions(w).filter((x) => !all.includes(x)), []) }

test('rules are told in plain language', () => {
  assert.equal(A.sayAction(world, world.rules[0]), 'Use Pass with Archive door')
  assert.equal(A.sayRule(world, world.rules[0]), 'If the Archive door is “Locked”: play the sound “door”, then change the Archive door to “Open”, then take the Pass away, then say “The reader swallows the pass and turns green. The door is open.”.')
  assert.equal(A.sayRule(world, { ...world.rules[1], once: true }, 'No.'), 'Say “It just came from there. The reader is beside the door.”. Only once. Otherwise say “No.”.')
  for (const [k] of A.TESTS) assert.ok(!A.sayTest(world, A.testFor(world, k)).includes('undefined'))
  for (const [k] of A.DEEDS) assert.ok(!A.sayDeed(world, A.deedFor(world, k, world.rooms[0])).includes('undefined'))
})

test('the line for everything else is kept with the thing, or as the last rule for two things', () => {
  const one = A.withFallback(world, 3, 'It stays shut.')
  assert.equal(A.fallback(one, 3), 'It stays shut.')
  assert.equal(A.objects(one).find((o) => o.id === 'door')!.replies.open, 'It stays shut.')
  const two = A.withFallback(world, 0, 'Nothing more happens.')
  assert.equal(A.fallback(two, 0), 'Nothing more happens.')
  assert.equal(two.rules.length, world.rules.length + 1)
  assert.deepEqual(A.withFallback(two, 0, '').rules, world.rules)
  assert.equal(JSON.stringify(world), frozen, 'the old world is never touched')
})

test('rooms are linked both ways, and one-way and broken ways are found', () => {
  const made = A.addRoom(world), both = A.link(made.world, 'hall', made.id, true)
  whole(both)
  const mine = A.ways(both).filter((x) => x.from === made.id || x.to === made.id)
  assert.deepEqual(mine.map((x) => [x.oneWay, x.broken]), [[false, false], [false, false]])
  const door = both.rooms.find((r) => r.id === made.id)!.objects[0]
  assert.deepEqual(A.objects(both).find((o) => o.to === made.id)!.arrive!.at, door.stand!.at)
  const single = A.link(made.world, 'hall', made.id, false)
  assert.ok(A.ways(single).find((x) => x.to === made.id)!.oneWay)
  assert.ok(A.ways({ ...single, rooms: single.rooms.filter((r) => r.id !== made.id) }).some((x) => x.broken))
  assert.deepEqual(A.columns(both), [['hall'], ['archive', made.id]])
  assert.deepEqual(A.columns(made.world), [['hall'], ['archive'], [made.id]], 'a room without a way is still on the map')
})

test('a copied room gets ids of its own, with the rules about its things', () => {
  const { world: w, id } = A.copyRoom(world, 'archive')
  whole(w)
  const room = w.rooms.find((r) => r.id === id)!
  assert.equal(room.objects.length, 4)
  assert.equal(room.objects.find((o) => o.id.startsWith('way_back'))!.to, 'hall')
  const cabinet = room.objects.find((o) => o.id.startsWith('cabinet'))!.id
  assert.equal(w.rules.length, world.rules.length + 2)
  assert.ok(w.rules.slice(-2).every((r) => r.what === cabinet) && w.rules.at(-2)!.when[0].what === cabinet)
  assert.deepEqual(w.rules.slice(0, world.rules.length), world.rules)
  whole(A.copyRoom(w, id).world)
})

test('nothing is taken out without a word, and nothing is left that points to it', () => {
  assert.ok(A.uses(world, 'pass').length >= 6)
  assert.deepEqual(A.uses(world, 'clock'), [])
  for (const id of ids(world).filter((x) => x !== 'home')) { const w = A.remove(world, id); whole(w); assert.ok(!ids(w).includes(id), id) }
  assert.equal(A.remove(world, 'home'), world, 'a game keeps one ending')
  const other = A.remove(world, 'pass', 'page')
  whole(other)
  assert.equal(other.rules.length, world.rules.length)
  assert.equal(other.rules[0].what, 'page')
  const moved = A.remove(world, 'hall', 'archive')
  whole(moved)
  assert.deepEqual([moved.room, moved.actors[0].room, moved.items[0].room], ['archive', 'archive', 'archive'])
  const there = moved.rooms[0]
  for (const p of [moved.place, moved.actors[0].place, moved.items[0].stand!]) assert.notEqual(there.floor[p.at[1]][p.at[0]], '.')
  assert.equal(there.objects.find((o) => o.id === 'way_back')!.to, '')
})

test('a thing that is moved takes its place to stand along, but never off the floor', () => {
  const w = A.moveThing(world, 'desk', [3, 4])
  const desk = A.objects(w).find((o) => o.id === 'desk')!
  assert.deepEqual([desk.at, desk.stand!.at], [[3, 4], [3, 7]])
  const far = A.objects(A.moveThing(world, 'crate', [30, 0])).find((o) => o.id === 'crate')!
  assert.deepEqual(far.at, [18, 0])
  assert.notEqual(world.rooms[1].floor[far.stand!.at[1]][far.stand!.at[0]], '.')
})

test('clues say where they come from and what needs them', () => {
  const pass = A.clues(world).find((c) => c.id === 'pass')!
  assert.deepEqual(pass.from, ['picking it up in “The front hall”'])
  assert.ok(pass.needs.includes('Use Pass with Archive door'))
  assert.deepEqual(A.clues(world).find((c) => c.id === 'door=open')!.from, ['Use Pass with Archive door'])
})

test('steps can be taken back and forward, and one stroke is one step', () => {
  let h = A.begin(world)
  h = A.step(h, A.paint(h.now, 'hall', 'floor', [[8, 6]], '#'), 'stroke 1')
  h = A.step(h, A.paint(h.now, 'hall', 'floor', [[9, 6]], '#'), 'stroke 1')
  assert.equal(h.past.length, 1)
  assert.equal(A.step(h, A.paint(h.now, 'hall', 'floor', [[9, 6], [99, 99]], '#')), h, 'painting the same is no step')
  const now = h.now
  h = A.undo(h)
  assert.equal(h.now, world)
  assert.equal(A.redo(h).now, now)
  assert.equal(A.undo(A.begin(world)).now, world)
})

test('a fault leads to the part it is about', () => {
  assert.deepEqual(A.spotOf(world, 'rooms.hall.objects.door.stand'), { tab: 'room', id: 'door' })
  assert.deepEqual(A.spotOf(world, 'rules.3.then.0'), { tab: 'rules', n: 3 })
  assert.deepEqual(A.spotOf(world, 'talks.guard_talk.hello'), { tab: 'talks', id: 'guard_talk' })
  assert.deepEqual(A.spotOf(world, 'rooms.hall.enter.0.then.1'), { tab: 'rules', id: 'hall' })
  assert.deepEqual(A.spotOf(world, 'endings.home'), { tab: 'story' })
})

const kit: Kit = {
  blocks: { ' ': { color: 0, rows: Array(16).fill('........') }, '#': { color: 1, rows: Array(16).fill('11111111') }, k: { color: 7, rows: Array(16).fill('.33.....') } },
  stamps: [{ id: 'wall', kind: 'wall', size: [1, 1], rows: ['#'] }, { id: 'key', kind: 'thing', size: [1, 1], rows: ['k'] }], people: {},
}
test('a small thing lets the block below it show, and own pictures get letters of their own', () => {
  const p = pictures(kit, [])
  const on = over(p.blocks.k, p.blocks['#'])
  assert.deepEqual([on.rows[0], on.colors], ['13311111', [7, 1, 7, 1]])
  const mine = ownFrom(p, [], 'key'), two = emptyOwn([mine], 'Key', [2, 2])
  assert.deepEqual([mine.clear, two.letter.charCodeAt(0) - mine.letter.charCodeAt(0), two.id], [true, 1, 'own_key_2'])
  assert.equal(freeLetter([two], 1), mine.letter)
  const all = pictures(kit, [mine, two])
  assert.deepEqual(all.blocks[mine.letter], p.blocks.k)
  const room = { ...world.rooms[0], blocks: Array(8).fill('#'.repeat(20)), decor: [{ art: mine.id, at: [3, 2] as A.Step }], objects: [] }
  assert.equal(roomBlocks(all, { ...world, items: [] }, room)[43].rows[0], '13311111')
})

test('a picture from a file keeps to the colors of the C64', () => {
  const palette = ['#000000', '#ffffff', '#880000', '#aaffee', '#cc44cc', '#00cc55', '#0000aa', '#eeee77', '#dd8855', '#664400', '#ff7777', '#333333', '#777777', '#aaff66', '#0088ff', '#bbbbbb']
  const px = new Uint8ClampedArray(8 * 16 * 4)
  for (let i = 0; i < 128; i++) px.set(i % 8 < 4 ? [0, 200, 80, 255] : i % 8 < 6 ? [220, 140, 80, 255] : [0, 0, 0, 0], i * 4)
  const got = convert(px, [1, 1], [9, 8], palette)
  assert.equal(got.dots.split('/')[0], '333322..')
  assert.deepEqual([got.colors[0], got.colors[2], got.clear], ['5', '5', true])
})

test('a suggested change takes along what it needs, and drops what needs it', () => {
  const c = [{ n: 0, needs: [] }, { n: 1, needs: [0] }, { n: 2, needs: [1] }, { n: 3, needs: [] }]
  assert.deepEqual(A.toggled(c, [3], 2), [0, 1, 2, 3])
  assert.deepEqual(A.toggled(c, [0, 1, 2, 3], 0), [3])
  assert.deepEqual(A.toggled(c, [0, 1, 2], 2), [0, 1])
})
