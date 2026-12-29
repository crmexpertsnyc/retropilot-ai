import { useEffect, useRef, useState } from 'react'
import type { PointerEvent } from 'react'
import {
  FACES, FLOOR, HIGH, MOST, WIDE, addItem, addObject, addPerson, addRoom, addTalk, columns, copyRoom, link, moveThing, nameOf, paint, putRoom, putThing, renameState, things, uses, ways, words,
} from '../services/adventure'
import type { Face, Item, Own, Person, Place, Room, Step, Thing, Verb } from '../services/adventure'
import { blocksOf, convert, emptyOwn, ownFrom } from '../services/roomPicture'
import { COLOR_NAMES, line } from '../services/sprites'
import { Num } from './LevelEditor'
import { Check, NameField, Pick, Tabs, Tests, Text, VERB_OPTIONS } from './AdventureParts'
import type { Ed } from './AdventureParts'
import { PersonPic, RoomCanvas, RoomThumb, StampPic, StepPicker } from './RoomCanvas'

// ------------------------------------------------------------------ the map
const BOX = 190, GAP = 70, TALL = 132
export function WorldMap({ ed }: { ed: Ed }) {
  const { w, room } = ed
  const [to, setTo] = useState(''), [back, setBack] = useState(true)
  const cols = columns(w), all = ways(w)
  const at = Object.fromEntries(cols.flatMap((c, x) => c.map((id, y) => [id, [x * (BOX + GAP) + 8, y * (TALL + 28) + 8]])))
  const wide = cols.length * (BOX + GAP) - GAP + 16, high = Math.max(...cols.map((c) => c.length)) * (TALL + 28) + 8
  const out = all.filter((x) => x.from === room.id), others = w.rooms.filter((r) => r.id !== room.id)
  const target = others.some((r) => r.id === to) ? to : others[0]?.id ?? ''
  const full = w.rooms.length >= MOST.rooms
  // two ways between the same rooms are one line
  const lines = [...new Map(all.filter((x) => !x.broken && x.from !== x.to).map((x) => [[x.from, x.to].sort().join(' '), x])).values()]
  return <>
    <div className="ad-map" tabIndex={0} role="region" aria-label="Map of the rooms">
      <div style={{ width: wide, height: high, position: 'relative' }}>
        <svg width={wide} height={high} aria-hidden="true"><defs><marker id="ad-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L8 4L0 8z" /></marker></defs>
          {lines.map((x) => {
            const [a, b] = [at[x.from], at[x.to]], right = b[0] > a[0], same = b[0] === a[0]
            const [x1, x2] = same ? [a[0] + BOX - 30, b[0] + BOX - 30] : right ? [a[0] + BOX, b[0]] : [a[0], b[0] + BOX]
            const [y1, y2] = same ? (b[1] > a[1] ? [a[1] + TALL, b[1]] : [a[1], b[1] + TALL]) : [a[1] + TALL / 2, b[1] + TALL / 2]
            return <line key={x.from + x.to} x1={x1} y1={y1} x2={x2} y2={y2} className={x.oneWay ? 'one' : ''} markerEnd={x.oneWay ? 'url(#ad-arrow)' : undefined} />
          })}</svg>
        {w.rooms.map((r) => <button key={r.id} type="button" className={`ad-box ${r.id === room.id ? 'on' : ''}`} aria-pressed={r.id === room.id} style={{ left: at[r.id][0], top: at[r.id][1], width: BOX, height: TALL }}
          onClick={() => ed.showRoom(r.id)} onDoubleClick={() => ed.go({ tab: 'room', id: r.id })}>
          <RoomThumb art={ed.art} w={w} room={r} /><span>{r.id === w.room && '★ '}{r.name}</span></button>)}
      </div>
    </div>
    <p className="muted small">★ The game begins there. An arrow is a way without a way back.</p>
    <div className="row-actions">
      <button type="button" className="btn" disabled={full} onClick={() => { const n = addRoom(w, room); ed.set(n.world); ed.showRoom(n.id) }}>New room</button>
      <button type="button" className="btn" disabled={full} onClick={() => { const n = copyRoom(w, room.id); ed.set(n.world); ed.showRoom(n.id) }}>Copy this room</button>
    </div>
    <h3>{room.name}</h3>
    <div className="gs-form"><Text label="Name of the room" value={room.name} max={24} set={(name) => ed.set((x) => putRoom(x, room.id, { name }), `name ${room.id}`)} /></div>
    <h4>Ways out</h4>
    {out.length ? <ul className="pane-list">{out.map((x, i) => <li key={i}><span className="gs-grow"><strong>{nameOf(w, x.by)}</strong> to {x.broken ? <span className="gs-warn">a room that does not exist</span> : `“${nameOf(w, x.to)}”`}
      {x.oneWay && !x.broken && <span className="muted small"> · no way back</span>}{x.closed && <span className="muted small"> · only when a condition is true</span>}</span>
      <button type="button" className="btn btn-sm" onClick={() => ed.go({ tab: 'room', id: x.by })}>Change</button></li>)}</ul> : <p className="muted">No way leads out of here.</p>}
    {target && <div className="ad-line"><Pick bare label="Connect with" value={target} options={others.map((r) => [r.id, r.name])} set={setTo} />
      <Check label="and back" on={back} set={setBack} /><button type="button" className="btn btn-sm" onClick={() => ed.set(link(w, room.id, target, back))}>Connect with a door</button></div>}
    <div className="row-actions">
      <button type="button" className="btn btn-primary" onClick={() => ed.go({ tab: 'room', id: room.id })}>Draw this room</button>
      {w.room !== room.id && <button type="button" className="btn" onClick={() => ed.go({ tab: 'story' })}>Where the game begins</button>}
      <button type="button" className="btn btn-ghost" disabled={w.rooms.length === 1} onClick={() => ed.drop(room.id)}>Delete this room</button>
    </div>
  </>
}

// ------------------------------------------------------------------ one room
type Tool = 'move' | 'paint' | 'floor' | 'decor' | 'area'
const LAYERS: [string, string][] = [['#', 'Floor'], ['+', 'Floor behind the scenery'], ['.', 'No floor']]

export function RoomDesk({ ed }: { ed: Ed }) {
  const { w, art, room, picked } = ed
  const [tool, setTool] = useState<Tool>('move')
  const [letter, setLetter] = useState('&'), [layer, setLayer] = useState('#'), [stamp, setStamp] = useState('lamp')
  const [show, setShow] = useState({ floor: false, areas: true, stands: false })
  const [states, setStates] = useState<Record<string, string>>({})
  const stroke = useRef(0), held = useRef<{ id: string; off: Step } | null>(null), corner = useRef<Step>([0, 0])
  const here = things(w).filter((x) => 'room' in x ? x.room === room.id : room.objects.some((o) => o.id === x.id))
  const it = here.find((x) => x.id === picked)
  const count = ed.review?.blocks?.find((b) => b.id === room.id)
  const walls = art.pics.stamps.filter((s) => s.size[0] * s.size[1] === 1 && ['wall', 'floor', 'outside', 'own'].includes(s.kind))
  const feet = (a: Person) => Math.floor(a.place.at[1] / 2) + 2
  /** What is seen at a block: people first, then things to carry, then the smallest thing, as in the game. */
  const under = ([x, y]: Step): string => here.filter((t): t is Person => 'place' in t).find((a) => a.place.at[0] === x && y <= feet(a) && y > feet(a) - 3)?.id
    ?? here.find((t) => 'takes' in t && t.at[0] === x && t.at[1] === y)?.id
    ?? [...room.objects].sort((a, b) => a.size[0] * a.size[1] - b.size[0] * b.size[1]).find((o) => x >= o.at[0] && y >= o.at[1] && x < o.at[0] + o.size[0] && y < o.at[1] + o.size[1])?.id ?? ''
  const act = (cells: Step[], first: boolean) => {
    if (first) stroke.current++
    const mark = `stroke ${stroke.current}`, end = cells[cells.length - 1]
    if (tool === 'paint') return ed.set((x) => paint(x, room.id, 'blocks', cells, letter), mark)
    if (tool === 'floor') return ed.set((x) => paint(x, room.id, 'floor', cells, layer), mark)
    if (tool === 'decor') {
      if (!first) return
      const s = art.pics.stamps.find((x) => x.id === stamp)!, at: Step = [Math.min(end[0], WIDE - s.size[0]), Math.min(end[1], HIGH - s.size[1])]
      const old = room.decor.findIndex((d) => d.art === stamp && d.at[0] === at[0] && d.at[1] === at[1])
      if (old < 0 && room.decor.length >= 30) return
      return ed.set((x) => putRoom(x, room.id, { decor: old >= 0 ? room.decor.filter((_, i) => i !== old) : [...room.decor, { art: stamp, at }] }))
    }
    if (tool === 'area') {
      if (!it || !('states' in it)) return
      if (first) corner.current = end
      const [a, b] = [corner.current, end], at: Step = [Math.min(a[0], b[0]), Math.min(a[1], b[1])]
      return ed.set((x) => putThing<Thing>(x, it.id, (o) => ({ ...o, at, size: [Math.abs(a[0] - b[0]) + 1, Math.abs(a[1] - b[1]) + 1] })), mark)
    }
    if (first) {
      const id = under(end), t = here.find((x) => x.id === id)
      ed.pick(id)
      held.current = t ? { id, off: 'place' in t ? [0, end[1] - feet(t)] : [end[0] - t.at[0], end[1] - t.at[1]] } : null
      return
    }
    if (!held.current) return
    const { id, off } = held.current, person = w.actors.some((a) => a.id === id), to: Step = [end[0] - off[0], end[1] - off[1]]
    ed.set((x) => moveThing(x, id, person ? [to[0], Math.max(0, Math.min(FLOOR - 1, (to[1] - 2) * 2))] : to), mark)
  }
  const nudge = (dx: number, dy: number) => { if (it) ed.set((x) => { const now = things(x).find((t) => t.id === it.id)!; const [a, b] = 'place' in now ? now.place.at : now.at; return moveThing(x, it.id, [a + dx, b + dy]) }) }
  const s = art.pics.stamps.find((x) => x.id === stamp)
  return <>
    <Tabs label="Room" now={room.id} options={w.rooms.map((r) => [r.id, r.name])} set={ed.showRoom} />
    <Tabs label="What to do in the picture" now={tool} set={(t) => setTool(t as Tool)} options={[['move', 'Choose and move'], ['paint', 'Walls and ground'], ['decor', 'Decoration'], ['floor', 'Where one can walk'], ['area', 'Area of a thing']]} />
    <RoomCanvas art={art} w={w} room={room} grid={tool === 'floor' ? 'floor' : 'blocks'} act={act} shows={{ ...show, floor: show.floor || tool === 'floor', picked, states }}
      label={`Room ${room.name}.`} hover={(at) => tool === 'floor' ? LAYERS.find(([c]) => c === room.floor[at[1]][at[0]])![1] : nameOf(w, under(at)).replace('…', 'nothing to point at')} />
    <div className="ad-line">
      <Check label="Floor" on={show.floor} set={(floor) => setShow({ ...show, floor })} /><Check label="Areas to point at" on={show.areas} set={(areas) => setShow({ ...show, areas })} />
      <Check label="Where one stands" on={show.stands} set={(stands) => setShow({ ...show, stands })} />
      {count && <span className={count.blocks > count.most ? 'gs-warn' : 'muted'} role="status">{count.blocks} of {count.most} different blocks</span>}
    </div>
    {tool === 'paint' && <div className="gs-blocks" role="group" aria-label="Paint with">{walls.map((x) => <button key={x.id} type="button" className={x.rows[0] === letter ? 'on' : ''} aria-pressed={x.rows[0] === letter} onClick={() => setLetter(x.rows[0])}><StampPic art={art} id={x.id} two={room.colors} />{x.name}</button>)}</div>}
    {tool === 'floor' && <><Tabs label="Paint with" now={layer} options={LAYERS} set={setLayer} /><p className="muted small">Green: people walk in front of things. Yellow: things with a yellow or green picture part hide them, for example behind a counter.</p></>}
    {tool === 'area' && <p className="muted small" role="status">{it && 'states' in it ? `Draw a box: that is where a player points at “${it.name}”.` : 'First choose a thing with “Choose and move” or in the list below. Things to carry and people have a fixed area.'}</p>}
    {tool === 'decor' && <p className="muted small">Click where “{s?.name}” should be. Click it again to take it out. Decoration is only to look at. {room.decor.length} of 30.</p>}
    {tool === 'decor' && room.decor.length > 0 && <div className="row-actions"><button type="button" className="btn btn-sm" onClick={() => ed.set((x) => putRoom(x, room.id, { decor: room.decor.slice(0, -1) }))}>Take out the newest</button></div>}
    {(tool === 'decor' || tool === 'move') && <Shelf ed={ed} stamp={stamp} setStamp={setStamp} adding={tool === 'move'} />}

    <h3>In this room</h3>
    <div className="gs-blocks" role="group" aria-label="Things in this room">
      {here.map((x) => <button key={x.id} type="button" className={x.id === picked ? 'on' : ''} aria-pressed={x.id === picked} onClick={() => ed.pick(x.id)}>
        {'hair' in x ? <PersonPic art={art} who={x} walks={false} /> : <StampPic art={art} id={'art' in x ? x.art : x.states[x.state] ?? ''} two={room.colors} most={2} />}{x.name || '(no name)'}</button>)}
      {!here.length && <p className="muted">Nothing yet.</p>}
    </div>
    {it && <section className="ad-panel" aria-label={it.name} key={it.id}>
      <header className="card-head"><h3>{it.name}</h3><div className="row-actions" role="group" aria-label="Move it">
        <button type="button" className="btn btn-sm" aria-label="Move left" onClick={() => nudge(-1, 0)}>←</button><button type="button" className="btn btn-sm" aria-label="Move right" onClick={() => nudge(1, 0)}>→</button>
        <button type="button" className="btn btn-sm" aria-label="Move up" onClick={() => nudge(0, -1)}>↑</button><button type="button" className="btn btn-sm" aria-label="Move down" onClick={() => nudge(0, 1)}>↓</button></div></header>
      {'hair' in it ? <PersonForm ed={ed} a={it} /> : 'takes' in it ? <ItemForm ed={ed} i={it} /> : <ObjectForm ed={ed} o={it} shown={states[it.id] ?? it.state} setShown={(v) => setStates({ ...states, [it.id]: v })} />}
      <div className="row-actions"><button type="button" className="btn" onClick={() => ed.go({ tab: 'rules', id: it.id })}>What happens with it</button>
        <button type="button" className="btn btn-ghost" onClick={() => ed.drop(it.id)}>Delete {it.name}</button></div>
    </section>}
    <details><summary>Colors of the room</summary><p className="muted small">All blocks share these two colors and black. Each block adds one color of its own.</p>
      {[0, 1].map((k) => <Swatches key={k} label={`Color ${k + 1}`} palette={art.palette} value={room.colors[k]} most={16} set={(c) => ed.set((x) => putRoom(x, room.id, { colors: k ? [room.colors[0], c] : [c, room.colors[1]] }))} />)}</details>
    <OwnPictures ed={ed} stamp={stamp} />
  </>
}

export function Swatches({ label, palette, value, most, set }: { label: string; palette: string[]; value: number; most: number; set: (c: number) => void }) {
  return <div className="field">{label}<div className="gs-swatches" role="group" aria-label={label}>{palette.slice(0, most).map((hex, i) => <button key={i} type="button" style={{ background: hex }} title={COLOR_NAMES[i]} aria-label={COLOR_NAMES[i]} aria-pressed={i === value} className={i === value ? 'on' : ''} onClick={() => set(i)} />)}</div></div>
}

const SHELVES: [string, string, string[]][] = [['all', 'All', []], ['door', 'Doors', ['door']], ['inside', 'Inside', ['window', 'sign', 'hanging', 'furniture', 'machine']], ['outside', 'Outside', ['outside']], ['thing', 'Small things', ['thing']], ['own', 'Yours', []]]
/** The pictures to choose from, and buttons that put one into the room. */
function Shelf({ ed, stamp, setStamp, adding }: { ed: Ed; stamp: string; setStamp: (id: string) => void; adding: boolean }) {
  const { w, art, room } = ed
  const [shelf, setShelf] = useState('all'), [open, setOpen] = useState(false)
  const shown = art.pics.stamps.filter((s) => !['wall', 'floor'].includes(s.kind) && (shelf === 'all' || (shelf === 'own' ? s.id.startsWith('own_') : SHELVES.find(([k]) => k === shelf)![2].includes(s.kind))))
  const s = art.pics.stamps.find((x) => x.id === stamp) ?? shown[0]
  const free = (): Step => {
    for (const y of [2, 1, 4, 3, 5, 0]) for (let x = 3; x < WIDE - s.size[0]; x++) if (y + s.size[1] <= HIGH && !room.objects.some((o) => x < o.at[0] + o.size[0] && x + s.size[0] > o.at[0] && y < o.at[1] + o.size[1] && y + s.size[1] > o.at[1])) return [x, y]
    return [9, 2]
  }
  const add = (made: { world: Ed['w']; id: string }) => { ed.set(made.world); ed.pick(made.id) }
  const name = s?.name.replace(/ (open|dark|off|on|at night)$/, '') ?? ''
  const all = w.rooms.reduce((n, r) => n + r.objects.length, 0)
  const people = w.actors.filter((a) => a.room === room.id).length
  const list = <><Tabs label="Kind of picture" now={shelf} options={SHELVES.map(([k, t]) => [k, t])} set={setShelf} />
    <div className="gs-blocks ad-shelf" role="group" aria-label="Pictures">{shown.map((x) => <button key={x.id} type="button" className={x.id === stamp ? 'on' : ''} aria-pressed={x.id === stamp} onClick={() => setStamp(x.id)}><StampPic art={art} id={x.id} two={room.colors} />{x.name}</button>)}{!shown.length && <p className="muted">None yet. Draw one below.</p>}</div></>
  if (!adding) return list
  return <details open={open} onToggle={(e) => setOpen(e.currentTarget.open)}><summary>Add something to this room</summary>
    {open && <>{list}
      <div className="row-actions">
        <button type="button" className="btn" disabled={room.objects.length >= MOST.objects || all >= 96} onClick={() => add(addObject(w, room.id, name, s.id, free(), s.size))}>Add {s.name} as a thing</button>
        <button type="button" className="btn" disabled={w.items.length >= MOST.items || s.size[0] * s.size[1] > 1} title={s.size[0] * s.size[1] > 1 ? 'Things to carry are one block in size' : undefined} onClick={() => add(addItem(w, room.id, name, s.id, free()))}>Add it to carry</button>
        <button type="button" className="btn" disabled={w.actors.length >= MOST.actors || people >= 2} title={people >= 2 ? 'At most two people fit into a room' : undefined} onClick={() => add(addPerson(w, room.id, `Person ${w.actors.length + 1}`))}>Add a person</button>
      </div></>}
  </details>
}

// ------------------------------------------------------------------ the fields of a thing
const REPLIES: Verb[] = ['use', 'open', 'close', 'push', 'pull', 'take', 'talk', 'give']
function Common({ ed, x, max }: { ed: Ed; x: Item | Thing | Person; max: number }) {
  const put = (v: Partial<Item>) => ed.set((w) => putThing<Item>(w, x.id, (o) => ({ ...o, ...v })), `${x.id} ${Object.keys(v)[0]}`)
  const [more, setMore] = useState<Verb | ''>('')
  const shown = REPLIES.filter((v) => v in x.replies || v === more)
  return <>
    <div className="gs-form"><Text label="Name" value={x.name} max={max} set={(name) => put({ name })} />
      <Pick label="Usual action" value={x.default} options={VERB_OPTIONS} set={(v) => put({ default: v as Verb })} /></div>
    <Text label="When the player looks at it" value={x.look} max={400} lines={2} set={(look) => put({ look })} hint="Nothing special about it." />
    {shown.map((v) => <Text key={v} label={`Answer to “${VERB_OPTIONS.find(([k]) => k === v)![1]}”`} value={x.replies[v] ?? ''} max={400} set={(t) => { setMore(v); put({ replies: { ...x.replies, [v]: t } }) }} />)}
    <Pick label="Add an answer to another action" value="" none="Choose…" options={VERB_OPTIONS.filter(([v]) => REPLIES.includes(v as Verb) && !shown.includes(v as Verb))} set={(v) => setMore(v as Verb)} />
  </>
}
function Stand({ ed, room, value, label, set }: { ed: Ed; room: Room; value: Place | null; label: string; set: (p: Place | null) => void }) {
  return <><StepPicker art={ed.art} w={ed.w} room={room} value={value} label={label} pick={(at) => set({ at, face: value?.face ?? 'front' })} />
    {value && <Pick label={`${label}, looking`} value={value.face} options={FACES} set={(f) => set({ ...value, face: f as Face })} />}</>
}
function ObjectForm({ ed, o, shown, setShown }: { ed: Ed; o: Thing; shown: string; setShown: (state: string) => void }) {
  const { w, art, room } = ed
  const put = (v: Partial<Thing>, mark = Object.keys(v)[0]) => ed.set((x) => putThing<Thing>(x, o.id, (t) => ({ ...t, ...v })), `${o.id} ${mark}`)
  const names = Object.keys(o.states), there = w.rooms.find((r) => r.id === o.to)
  const lead = (to: string) => {
    const r = w.rooms.find((x) => x.id === to)
    if (!r) return put({ to: '', arrive: null, when: [], blocked: '' })
    const back = r.objects.find((x) => x.to === room.id)?.stand
    put({ to, arrive: { at: back?.at ?? link(w, room.id, to, false).rooms.find((x) => x.id === room.id)!.objects.at(-1)!.arrive!.at, face: 'front' }, stand: o.stand ?? { at: [Math.min(19, o.at[0]), 9], face: 'front' }, default: 'walk' })
  }
  return <><Common ed={ed} x={o} max={16} />
    <div className="gs-form">
      <Num label="Blocks wide" value={o.size[0]} min={1} max={WIDE - o.at[0]} set={(n) => put({ size: [Math.round(n), o.size[1]] })} /><Num label="Blocks high" value={o.size[1]} min={1} max={HIGH - o.at[1]} set={(n) => put({ size: [o.size[0], Math.round(n)] })} />
      {o.stand && <Stand ed={ed} room={room} value={o.stand} label="Stands to use it at" set={(stand) => put({ stand })} />}
      <Check label="It can be reached" on={!!o.stand} set={(on) => put({ stand: on ? { at: w.place.at, face: 'front' } : null, ...(!on && { to: '', arrive: null, when: [] }) })} />
    </div>
    <fieldset className="ad-list"><legend>States and their pictures</legend>
      {names.map((s) => <div key={s} className="ad-line"><NameField bare label="Name of the state" value={words(s)} max={20} set={(name) => ed.set((x) => renameState(x, o.id, s, name))} />
        <StampPic art={art} id={o.states[s]} two={room.colors} most={1.5} /><Pick bare label={`Picture for ${words(s)}`} value={o.states[s]} none="No picture of its own" options={art.pics.stamps.map((x) => [x.id, x.name])} set={(v) => put({ states: { ...o.states, [s]: v } })} />
        <button type="button" className="btn btn-sm" aria-pressed={shown === s} onClick={() => setShown(s)}>Show</button>
        <button type="button" className="btn btn-sm btn-ghost" aria-label={`Take out the state ${words(s)}`} disabled={names.length === 1 || s === o.state || uses(w, o.id).length > 0 && JSON.stringify([w.rules, w.talks, w.hints, w.rooms.map((r) => [r.enter, r.objects.map((x) => x.when)])]).includes(`"what":"${o.id}","value":"${s}"`)}
          title="A state that is the first one or that a rule needs stays" onClick={() => put({ states: Object.fromEntries(Object.entries(o.states).filter(([k]) => k !== s)) })}>✕</button></div>)}
      <div className="ad-line"><button type="button" className="btn btn-sm" disabled={names.length >= 8} onClick={() => { let n = names.length + 1; while (`state_${n}` in o.states) n++; put({ states: { ...o.states, [`state_${n}`]: o.states[o.state] ?? '' } }) }}>Add a state</button>
        <Pick label="At the beginning" value={o.state} options={[...names.map((s): [string, string] => [s, words(s)]), ['gone', 'Not there']]} set={(state) => { put({ state }); setShown(state) }} /></div>
    </fieldset>
    <fieldset className="ad-list"><legend>A way to another room</legend>
      <div className="gs-form"><Pick label="Leads to" value={o.to} none="Nowhere" options={w.rooms.filter((r) => r.id !== room.id).map((r) => [r.id, r.name])} set={lead} />
        {there && <Stand ed={ed} room={there} value={o.arrive} label="Arrives at" set={(arrive) => arrive && put({ arrive })} />}</div>
      {there && <><Tests ed={ed} title="Open only if" tests={o.when} put={(when, also) => ed.set((x) => putThing<Thing>(also ? also(x) : x, o.id, (t) => ({ ...t, when, blocked: when.length && !t.blocked ? 'It is closed.' : t.blocked })))} />
        {o.when.length > 0 && <Text label="What the player reads when it is closed" value={o.blocked} max={400} set={(blocked) => put({ blocked })} />}</>}
    </fieldset></>
}
function ItemForm({ ed, i }: { ed: Ed; i: Item }) {
  const { art, room } = ed
  const put = (v: Partial<Item>) => ed.set((x) => putThing<Item>(x, i.id, (t) => ({ ...t, ...v })), `${i.id} ${Object.keys(v)[0]}`)
  return <><Common ed={ed} x={i} max={11} />
    <div className="gs-form"><Pick label="Picture" value={i.art} options={art.pics.stamps.filter((s) => s.size[0] * s.size[1] === 1).map((s) => [s.id, s.name])} set={(v) => put({ art: v })} />
      <Where ed={ed} i={i} />{i.room && <Stand ed={ed} room={room} value={i.stand} label="Stands to take it at" set={(stand) => put({ stand })} />}</div>
    <Check label="It can simply be picked up (otherwise a rule gives it)" on={i.takes} set={(takes) => put({ takes })} />
    <Check label="“Use” works on it alone, without a second thing" on={i.alone} set={(alone) => put({ alone })} /></>
}
export function Where({ ed, i }: { ed: Ed; i: Item }) {
  const now = i.carried ? '*' : i.room
  return <Pick label="At the beginning" value={now} none="Nowhere, until a rule gives it" options={[['*', 'The player carries it'], ...ed.w.rooms.map((r): [string, string] => [r.id, `In “${r.name}”`])]}
    set={(v) => ed.set((w) => putThing<Item>(w, i.id, (t) => {
      const r = w.rooms.find((x) => x.id === v)
      return { ...t, carried: v === '*', room: r?.id ?? '', stand: r ? { at: link(w, w.rooms.find((x) => x !== r)?.id ?? r.id, r.id, false).rooms.flatMap((x) => x.objects).find((o) => o.to === r.id)?.arrive?.at ?? w.place.at, face: 'front' } : null }
    }))} />
}
function PersonForm({ ed, a }: { ed: Ed; a: Person }) {
  const { w, art, room } = ed
  const [walks, setWalks] = useState(true)
  const put = (v: Partial<Person>) => ed.set((x) => putThing<Person>(x, a.id, (t) => ({ ...t, ...v })), `${a.id} ${Object.keys(v)[0]}`)
  return <><Common ed={ed} x={a} max={16} />
    <div className="gs-draw"><div><PersonPic art={art} who={a} walks={walks} /><Check label="Walking" on={walks} set={setWalks} /></div><LookForm art={art} who={a} put={put} /></div>
    <div className="gs-form"><Pick label="Room" value={a.room} options={w.rooms.map((r) => [r.id, r.name])} set={(v) => { put({ room: v }); ed.showRoom(v); ed.pick(a.id) }} />
      <Stand ed={ed} room={room} value={a.place} label="Stands at" set={(place) => place && put({ place })} />
      <Stand ed={ed} room={room} value={a.stand} label="The player talks from" set={(stand) => put({ stand })} />
      <Pick label="Conversation" value={a.talk} none="None" options={w.talks.map((t) => [t.id, words(t.id)])} set={(talk) => put({ talk })} /></div>
    <Check label="There from the beginning" on={a.present} set={(present) => put({ present })} />
    <div className="row-actions">{a.talk ? <button type="button" className="btn btn-sm" onClick={() => ed.go({ tab: 'talks', id: a.talk })}>Write the conversation</button>
      : <button type="button" className="btn btn-sm" disabled={w.talks.length >= MOST.talks} onClick={() => { const n = addTalk(w, a.id); ed.set(n.world); ed.go({ tab: 'talks', id: n.id }) }}>New conversation</button>}</div></>
}
export function LookForm({ art, who, put }: { art: Ed['art']; who: { hair: string; body: string; top: number; bottom: number }; put: (v: { hair?: string; body?: string; top?: number; bottom?: number }) => void }) {
  return <div className="gs-form"><Pick label="Head" value={who.hair} options={['short', 'long', 'cap', 'hat', 'bald'].map((x) => [x, words(x)])} set={(hair) => put({ hair })} />
    <Pick label="Clothes" value={who.body} options={[['trousers', 'Trousers'], ['coat', 'Coat']]} set={(body) => put({ body })} />
    <Swatches label="Color above" palette={art.palette} most={16} value={who.top} set={(top) => put({ top })} /><Swatches label="Color below" palette={art.palette} most={16} value={who.bottom} set={(bottom) => put({ bottom })} /></div>
}

// ------------------------------------------------------------------ pictures of one's own
function OwnPictures({ ed, stamp }: { ed: Ed; stamp: string }) {
  const { w, art, room } = ed
  const [at, setAt] = useState(''), [size, setSize] = useState<Step>([1, 1]), [problem, setProblem] = useState('')
  const now = w.own.find((o) => o.id === at)
  const add = (o: Own) => { ed.set({ ...w, own: [...w.own, o] }); setAt(o.id) }
  const from = art.pics.stamps.find((s) => s.id === stamp), full = w.own.length >= MOST.own
  const used = now && JSON.stringify([w.rooms.map((r) => [r.decor, r.objects.map((o) => o.states)]), w.items.map((i) => i.art)]).includes(`"${now.id}"`) || now && w.rooms.some((r) => blocksOf(now).some((l) => r.blocks.join('').includes(l)))
  const load = async (file: File) => {
    setProblem('')
    try {
      const img = await createImageBitmap(file), c = document.createElement('canvas')
      c.width = size[0] * 8; c.height = size[1] * 16
      const pen = c.getContext('2d', { willReadFrequently: true })!
      pen.imageSmoothingQuality = 'high'
      pen.drawImage(img, 0, 0, c.width, c.height)
      add({ ...emptyOwn(w.own, file.name.replace(/\.\w+$/, '').slice(0, 24) || 'Picture', size), ...convert(pen.getImageData(0, 0, c.width, c.height).data, size, room.colors, art.palette) })
    } catch { setProblem('This file can’t be read as a picture. Use a PNG, JPEG, GIF or WebP.') }
  }
  return <details><summary>Your own pictures{w.own.length > 0 && ` (${w.own.length})`}</summary>
    <p className="muted small">Draw walls, things and scenery yourself, or bring a picture along. Use only what is yours or what you may use. The colors 1 and 2 are those of the room, so a picture looks different in another room.</p>
    <div className="gs-form"><Num label="Blocks wide" value={size[0]} min={1} max={6} set={(n) => setSize([Math.round(n), size[1]])} /><Num label="Blocks high" value={size[1]} min={1} max={5} set={(n) => setSize([size[0], Math.round(n)])} /></div>
    <div className="row-actions">
      <button type="button" className="btn btn-sm" disabled={full} onClick={() => add(emptyOwn(w.own, 'My picture', size))}>Draw a new one</button>
      <label className="btn btn-sm gs-file">From a file<input type="file" disabled={full} accept="image/png,image/jpeg,image/gif,image/webp" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) void load(f) }} /></label>
      {from && <button type="button" className="btn btn-sm" disabled={full} onClick={() => add(ownFrom(art.pics, w.own, stamp))}>Change a copy of “{from.name}”</button>}
    </div>
    {problem && <p role="alert">{problem}</p>}
    {w.own.length > 0 && <div className="gs-blocks" role="group" aria-label="Your pictures">{w.own.map((o) => <button key={o.id} type="button" className={o.id === at ? 'on' : ''} aria-pressed={o.id === at} onClick={() => setAt(o.id)}><StampPic art={art} id={o.id} two={room.colors} />{o.name}</button>)}</div>}
    {now && <><DotDesk key={now.id} ed={ed} o={now} /><div className="row-actions"><button type="button" className="btn btn-ghost btn-sm" disabled={!!used} title={used ? 'It is used in a room' : undefined} onClick={() => { ed.set({ ...w, own: w.own.filter((o) => o !== now) }); setAt('') }}>Delete this picture</button>{used && <span className="muted small">It is used, so it can’t be deleted.</span>}</div></>}
  </details>
}
/** Draws dot by dot. A color of its own is set for the quarter of a block the dot is in, as on the C64. */
function DotDesk({ ed, o }: { ed: Ed; o: Own }) {
  const { art, room } = ed
  const [brush, setBrush] = useState('31')
  const [cur, setCur] = useState<Step | null>(null)
  const canvas = useRef<HTMLCanvasElement>(null), last = useRef<Step | null>(null), stroke = useRef(0)
  const wide = o.size[0] * 8, high = o.size[1] * 16, cell = Math.max(4, Math.floor(Math.min(320 / wide, 480 / high)))
  const rows = o.dots.split('/')
  useEffect(() => {
    const pen = canvas.current?.getContext('2d')
    if (!pen) return
    pen.fillStyle = '#000'
    pen.fillRect(0, 0, wide * cell * 2, high * cell)
    rows.forEach((r, y) => [...r].forEach((d, x) => {
      if (d === '.') return
      pen.fillStyle = art.palette[d === '3' ? Number(o.colors[(y >> 3) * o.size[0] * 2 + (x >> 2)]) : room.colors[Number(d) - 1]]
      pen.fillRect(x * cell * 2, y * cell, cell * 2, cell)
    }))
    for (let x = 0; x <= wide; x++) { pen.fillStyle = x % 4 ? 'rgba(255,255,255,.12)' : 'rgba(255,255,255,.4)'; pen.fillRect(x * cell * 2, 0, 1, high * cell) }
    for (let y = 0; y <= high; y++) { pen.fillStyle = y % 8 ? 'rgba(255,255,255,.12)' : 'rgba(255,255,255,.4)'; pen.fillRect(0, y * cell, wide * cell * 2, 1) }
    if (cur) { pen.strokeStyle = '#ff5'; pen.lineWidth = 2; pen.strokeRect(cur[0] * cell * 2 + 1, cur[1] * cell + 1, cell * 2 - 2, cell - 2) }
  })
  const draw = (cells: Step[], first: boolean) => {
    if (first) stroke.current++
    ed.set((w) => ({ ...w, own: w.own.map((x) => {
      if (x.id !== o.id) return x
      const d = x.dots.split('/').map((r) => [...r]), c = [...x.colors]
      for (const [a, b] of cells) if (d[b]?.[a]) { d[b][a] = brush[0]; if (brush[0] === '3') c[(b >> 3) * x.size[0] * 2 + (a >> 2)] = brush[1] }
      return { ...x, dots: d.map((r) => r.join('')).join('/'), colors: c.join('') }
    }) }), `dots ${stroke.current}`)
  }
  const put = (v: Partial<Own>) => ed.set((w) => ({ ...w, own: w.own.map((x) => x.id === o.id ? { ...x, ...v } : x) }), `${o.id} name`)
  const where = (e: PointerEvent<HTMLCanvasElement>): Step => { const b = e.currentTarget.getBoundingClientRect(); return [Math.floor((e.clientX - b.left) / b.width * wide), Math.floor((e.clientY - b.top) / b.height * high)] }
  const brushes: [string, string, string][] = [['.', o.clear ? 'See-through' : 'Black', '#000'], ['1', 'Color 1 of the room', art.palette[room.colors[0]]], ['2', 'Color 2 of the room', art.palette[room.colors[1]]], ...art.palette.slice(0, 8).map((hex, i): [string, string, string] => [`3${i}`, `Own: ${COLOR_NAMES[i]}`, hex])]
  return <div className="gs-draw">
    <canvas ref={canvas} className="gs-grid" width={wide * cell * 2} height={high * cell} tabIndex={0} role="img" aria-label={`${o.name}, ${wide} by ${high} dots. Arrow keys move, space draws.${cur ? ` Column ${cur[0] + 1}, row ${cur[1] + 1}.` : ''}`}
      onPointerDown={(e) => { setCur(null); e.currentTarget.setPointerCapture(e.pointerId); last.current = where(e); draw([last.current], true) }} onPointerMove={(e) => { if (last.current) { const to = where(e); draw(line(...last.current, ...to), false); last.current = to } }}
      onPointerUp={() => { last.current = null }} onPointerCancel={() => { last.current = null }}
      onKeyDown={(e) => {
        const go = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key], c = cur ?? [0, 0]
        if (go) setCur([Math.max(0, Math.min(wide - 1, c[0] + go[0])), Math.max(0, Math.min(high - 1, c[1] + go[1]))])
        else if (e.key === ' ' || e.key === 'Enter') { setCur(c as Step); draw([c as Step], true) } else return
        e.preventDefault()
      }} />
    <div><Text label="Name" value={o.name} max={24} set={(name) => put({ name })} />
      <div className="gs-brushes" role="group" aria-label="Draw with">{brushes.map(([b, label, hex]) => <button key={b} type="button" className={b === brush ? 'on' : ''} aria-pressed={b === brush} onClick={() => setBrush(b)}><i style={{ background: hex }} />{label}</button>)}</div>
      <Check label="What is behind it shows through" on={o.clear} set={(clear) => put({ clear })} /></div>
  </div>
}
