import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Modal } from '../components/common'
import { MOST, begin, nameOf, objects, redo, remove, spotOf, step, things, undo, uses, words } from '../services/adventure'
import type { History, Review, Spot, StoryState, World } from '../services/adventure'
import { errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import { pictures } from '../services/roomPicture'
import type { Drawings } from '../services/sprites'
import { Pick, Tabs } from './AdventureParts'
import type { Ed } from './AdventureParts'
import { RoomDesk, WorldMap } from './AdventureRoom'
import { Rules, Story, Talks, TestDesk } from './AdventureStory'
import type { Given } from './AdventureStory'
import { artOf } from './RoomCanvas'

type Tab = Spot['tab'] | 'test'
interface Draft { base: number; world: World }
const keyOf = (id: string) => `adventure.draft.${id}`
/** Work that was not saved, kept in this browser until it is saved or given up. */
function draftOf(id: string): Draft | null {
  try { const d = JSON.parse(localStorage.getItem(keyOf(id)) ?? 'null') as Draft | null; return d?.world?.rooms?.length ? d : null } catch { return null }
}

export function AdventureEditor({ id, world, version, art, busy, save, play, onDirty }: {
  id: string; world: World; version: number; art: Drawings; busy: boolean; save: (world: World, base: number) => Promise<number>
  play?: (world: World, level: number, given: Record<string, number> | null, name: string) => void; onDirty: (version: number | null) => void
}) {
  const [draft, setDraft] = useState(() => { const d = draftOf(id); return d && JSON.stringify(d.world) !== JSON.stringify(world) ? d : null })
  const [h, setH] = useState<History>(() => begin(draft?.base === version ? draft.world : world))
  const [saved, setSaved] = useState(world), [base, setBase] = useState(version)
  const [restored, setRestored] = useState(draft?.base === version)
  const [tab, setTab] = useState<Tab>('map'), [at, setAt] = useState(h.now.room), [picked, setPicked] = useState('')
  const [about, setAbout] = useState(''), [open, setOpen] = useState(-1), [talk, setTalk] = useState('')
  const [review, setReview] = useState<Review | null>(null), [problem, setProblem] = useState('')
  const [drop, setDrop] = useState<{ id: string; instead: string } | null>(null)
  const [start, setStart] = useState<StoryState | null>(null), [given, setGiven] = useState<Given>({ room: h.now.room, vars: {} })
  const [saving, setSaving] = useState(false)
  const [news, setNews] = useState<'' | 'same' | 'other'>(''), [mine, setMine] = useState<World | null>(null)
  const box = useRef<HTMLDivElement>(null)
  const w = h.now, dirty = w !== saved
  // another version came from elsewhere, for example by going back to an older one
  if (version !== base && !saving) {
    setBase(version)
    const theirs = JSON.stringify(world)
    if (theirs === JSON.stringify(saved)) { if (dirty) setNews('same') } // only a title or a tune: the work here still fits
    else if (theirs === JSON.stringify(w)) setSaved(w)
    else {
      if (dirty) { setMine(w); setNews('other') }
      setH(step(h, world)); setSaved(world)
    }
  }
  const room = w.rooms.find((r) => r.id === at) ?? w.rooms[0]
  const own = w.own, art2 = useMemo(() => artOf(art, pictures(art.kit!, own)), [art, own])
  useEffect(() => { onDirty(dirty ? version : null) }, [dirty, version, onDirty])
  useEffect(() => () => onDirty(null), [onDirty])
  useEffect(() => {
    const t = window.setTimeout(() => {
      try { if (dirty) localStorage.setItem(keyOf(id), JSON.stringify({ base, world: w })); else if (!draft) localStorage.removeItem(keyOf(id)) } catch { /* full or switched off: only the draft is missing */ }
    }, 250)
    return () => window.clearTimeout(t)
  }, [w, dirty, base, id, draft])
  useEffect(() => {
    let off = false
    const t = window.setTimeout(() => gameStudio.review(id, w).then((r) => { if (!off) { setReview(r); setProblem('') } }, (e) => { if (!off) { setReview(null); setProblem(errorMessage(e)) } }), 700)
    return () => { off = true; window.clearTimeout(t) }
  }, [w, id])
  useEffect(() => {
    if (!dirty) return
    const ask = (e: BeforeUnloadEvent) => e.preventDefault()
    window.addEventListener('beforeunload', ask)
    return () => window.removeEventListener('beforeunload', ask)
  }, [dirty])
  // the bar with Save stays below the bar of the whole app, which is one or two lines high
  useEffect(() => {
    const top = document.querySelector('.topbar')
    if (!top) return
    const o = new ResizeObserver(() => box.current?.style.setProperty('--ad-top', `${Math.round(top.getBoundingClientRect().height)}px`))
    o.observe(top)
    return () => o.disconnect()
  }, [])
  const set = useCallback((change: World | ((w: World) => World), mark = '') => setH((x) => step(x, typeof change === 'function' ? change(x.now) : change, mark)), [])
  const turn = (t: Tab) => { setTab(t); setOpen(-1) }
  const go = (to: Spot) => {
    turn(to.tab)
    if (to.tab === 'room' || to.tab === 'map') {
      const r = w.rooms.find((x) => x.id === to.id || x.objects.some((o) => o.id === to.id)) ?? w.rooms.find((x) => x.id === [...w.items, ...w.actors].find((y) => y.id === to.id)?.room)
      if (r) setAt(r.id)
      setPicked(to.id && to.id !== r?.id ? to.id : '')
    }
    if (to.tab === 'rules') { setAbout(to.id ?? ''); setOpen(to.n ?? -1) }
    if (to.tab === 'talks' && to.id) setTalk(to.id)
    box.current?.scrollIntoView({ block: 'start' })
  }
  const keep = async () => {
    setSaving(true)
    try { const n = await save(w, base); setSaved(w); setBase(n); setDraft(null); setRestored(false); setNews(''); setMine(null) } catch { /* the page says why */ } finally { setSaving(false) }
  }
  const ed: Ed = {
    w, art: art2, set, room, showRoom: (r) => { setAt(r); setPicked('') }, picked, pick: setPicked, review, go, drop: (x) => setDrop({ id: x, instead: '' }), test: (s) => { setStart(s); turn('test') },
  }
  const keys = (e: KeyboardEvent) => {
    if (!(e.ctrlKey || e.metaKey) || e.altKey || document.querySelector('[role=dialog]')) return
    // fields outside the editor keep their own undo
    if (e.target instanceof Element && e.target !== document.body && !box.current?.contains(e.target)) return
    const back = e.key.toLowerCase() === 'z' && !e.shiftKey, on = e.key.toLowerCase() === 'y' || e.key.toLowerCase() === 'z' && e.shiftKey
    if (e.key.toLowerCase() === 's') { e.preventDefault(); if (dirty && !busy) void keep() } else if (back || on) { e.preventDefault(); setH(back ? undo : redo) }
  }
  const keysRef = useRef(keys)
  useEffect(() => { keysRef.current = keys })
  // on the window: undo can take the field away that had the focus
  useEffect(() => { const f = (e: KeyboardEvent) => keysRef.current(e); window.addEventListener('keydown', f); return () => window.removeEventListener('keydown', f) }, [])
  const wrong = (review?.faults.length ?? 0) + (review?.story?.findings.length ?? 0), first = review?.faults[0] ?? review?.story?.findings[0]
  const used = drop ? uses(w, drop.id) : [], inside = drop ? w.rooms.find((r) => r.id === drop.id)?.objects.map((o) => o.name) ?? [] : []
  const like = drop ? others(w, drop.id) : []
  const level = (r: string) => w.rooms.findIndex((x) => x.id === r) + 1
  return <div ref={box} className="ad">
    <p className="muted small">For the Commodore 64: joystick, mouse or keys. Up to {MOST.rooms} rooms, {MOST.items} things to carry and {MOST.actors} people.{review?.sizes && ` This game uses ${Math.round(review.sizes.bytes / review.sizes.most_bytes * 100)} % of the memory.`}</p>
    {restored && dirty && <p role="status">Your unsaved work from last time is here again. <button type="button" className="btn btn-sm" onClick={() => { set(saved); setRestored(false) }}>Use the saved version instead</button></p>}
    {draft && draft.base !== version && draft.base !== base && <p role="status" className="gs-warn">There is unsaved work of yours from version {draft.base}, but the game has changed since. <button type="button" className="btn btn-sm" onClick={() => { set(draft.world); setDraft(null) }}>Use my work</button> <button type="button" className="btn btn-sm btn-ghost" onClick={() => { setDraft(null); localStorage.removeItem(keyOf(id)) }}>Throw it away</button></p>}
    {news === 'same' && <p role="status">The game was changed somewhere else meanwhile, but not its rooms or story. Your work is still here: save again.</p>}
    {news === 'other' && mine && <p role="status" className="gs-warn">The rooms or the story were changed somewhere else meanwhile. You see that newer version now. <button type="button" className="btn btn-sm" onClick={() => { set(mine); setNews(''); setMine(null) }}>Use my work instead</button> <button type="button" className="btn btn-sm btn-ghost" onClick={() => { setNews(''); setMine(null) }}>Keep the newer version</button></p>}
    <div className="ad-bar">
      <Tabs label="Part of the game" now={tab} set={(t) => turn(t as Tab)} options={[['map', 'Map'], ['room', 'Rooms'], ['rules', 'What happens'], ['talks', 'Conversations'], ['story', 'Story'], ['test', wrong ? `Test (${wrong})` : 'Test']]} />
      <div className="row-actions">
        <button type="button" className="btn btn-sm" disabled={!h.past.length} onClick={() => setH(undo)} title="Ctrl+Z">Undo</button><button type="button" className="btn btn-sm" disabled={!h.future.length} onClick={() => setH(redo)} title="Ctrl+Y">Redo</button>
        {play && <button type="button" className="btn btn-sm" disabled={busy || !!review?.faults.length || !review} title={review?.faults.length ? 'First repair what is listed under Test' : 'This room as it is now, also unsaved'} onClick={() => play(w, level(room.id), {}, room.name)}>Try this room</button>}
        <button type="button" className="btn btn-sm btn-primary" disabled={!dirty || busy} onClick={() => void keep()} title="Ctrl+S">{busy && saving ? 'Saving…' : 'Save'}</button>
      </div>
    </div>
    <p className="ad-state small" role="status">{dirty ? 'Not saved yet.' : 'Saved.'} {problem ? <span className="gs-warn">{problem}</span> : first && tab !== 'test' ? <><span className="gs-warn">{first.message}.</span> <button type="button" className="btn btn-sm btn-ghost" onClick={() => go(spotOf(w, first.where))}>Show</button></> : ''}</p>
    {tab === 'map' && <WorldMap ed={ed} />}
    {tab === 'room' && <RoomDesk ed={ed} />}
    {tab === 'rules' && <Rules ed={ed} about={about} setAbout={setAbout} open={open} setOpen={setOpen} />}
    {tab === 'talks' && <Talks ed={ed} at={talk} setAt={setTalk} />}
    {tab === 'story' && <Story ed={ed} />}
    {tab === 'test' && <TestDesk ed={ed} id={id} start={start} setStart={setStart} given={w.rooms.some((r) => r.id === given.room) ? given : { room: w.room, vars: {} }} setGiven={setGiven}
      play={play && ((from) => play(w, from ? level(from.room) : 1, from && from.vars, from ? nameOf(w, from.room) : ''))} />}
    {drop && <Modal open title={`Delete ${nameOf(w, drop.id)}?`} onClose={() => setDrop(null)} footer={<div className="row-actions">
      <button type="button" className="btn btn-danger" onClick={() => { set(remove(w, drop.id, drop.instead)); if (picked === drop.id) setPicked(''); setOpen(-1); setDrop(null) }}>{drop.instead ? `Delete, use ${nameOf(w, drop.instead)}` : 'Delete'}</button>
      <button type="button" className="btn" onClick={() => setDrop(null)}>Keep it</button></div>}>
      {inside.length > 0 && <p>These things in the room go with it: {inside.join(', ')}.</p>}
      {used.length > 0 ? <><p>It is used here:</p><ul>{used.map((x, i) => <li key={i}>{x}</li>)}</ul>
        {like.length > 0 && <Pick label="Use instead" value={drop.instead} none="Nothing: what needs it goes too" options={like} set={(instead) => setDrop({ ...drop, instead })} />}</> : <p>Nothing else uses it.</p>}
      <p className="muted small">You can take this back with Undo.</p></Modal>}
  </div>
}
/** What can take the place of something that is deleted: the same kind. */
function others(w: World, id: string): [string, string][] {
  const all: { id: string; name: string }[][] = [w.rooms, w.items, w.actors, objects(w), w.talks.map((t) => ({ id: t.id, name: words(t.id) })), w.endings.map((e) => ({ id: e.id, name: e.title })), w.flags.map((f) => ({ id: f, name: words(f) })), w.counters.map((f) => ({ id: f, name: words(f) }))]
  return all.find((x) => x.some((y) => y.id === id))?.filter((y) => y.id !== id).map((y): [string, string] => [y.id, y.name]) ?? things(w).map((x): [string, string] => [x.id, x.name])
}
