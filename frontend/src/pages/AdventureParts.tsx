import { useId, useState } from 'react'
import type { ReactNode } from 'react'
import { DEEDS, LAST, SOUNDS, TESTS, VERBS, among, deedFor, deedKind, firstStep, freshId, sayDeed, sayTest, statesOf, testFor, testKind } from '../services/adventure'
import type { Deed, Review, Room, Spot, StoryState, Test, World } from '../services/adventure'
import { StepPicker } from './RoomCanvas'
import type { Art } from './RoomCanvas'
import { Num } from './LevelEditor'

/** What all parts of the editor share. ``set``: a new world; steps with the same mark are undone together. */
export interface Ed {
  w: World; art: Art; set: (change: World | ((w: World) => World), mark?: string) => void
  room: Room; showRoom: (id: string) => void; picked: string; pick: (id: string) => void
  review: Review | null; go: (to: Spot) => void; drop: (id: string) => void; test: (start: StoryState) => void
}

export function Pick({ label, value, options, set, none, bare }: { label: string; value: string; options: [string, string][]; set: (v: string) => void; none?: string; bare?: boolean }) {
  const list = value && !options.some(([v]) => v === value) ? [...options, [value, `${value} (missing)`] as [string, string]] : options
  const box = <select aria-label={bare ? label : undefined} value={value} onChange={(e) => set(e.target.value)}>
    {(none !== undefined || !value) && <option value="">{none ?? 'Choose…'}</option>}
    {list.map(([v, text]) => <option key={v} value={v}>{text}</option>)}</select>
  return bare ? box : <label className="field">{label}{box}</label>
}
export function Text({ label, value, max, set, lines, bare, hint }: { label: string; value: string; max: number; set: (v: string) => void; lines?: number; bare?: boolean; hint?: string }) {
  const more = { value, maxLength: max, placeholder: hint, 'aria-label': bare ? label : undefined }
  const box = lines ? <textarea rows={lines} {...more} onChange={(e) => set(e.target.value)} /> : <input {...more} onChange={(e) => set(e.target.value)} />
  return bare ? box : <label className="field">{label}{box}</label>
}
export function Check({ label, on, set }: { label: string; on: boolean; set: (on: boolean) => void }) {
  return <label className="gs-check"><input type="checkbox" checked={on} onChange={(e) => set(e.target.checked)} />{label}</label>
}
/** A name that is only taken over when it is finished: with Enter or when the field is left. */
export function NameField({ label, value, max, set, bare }: { label: string; value: string; max: number; set: (v: string) => void; bare?: boolean }) {
  const [text, setText] = useState<string | null>(null)
  const done = () => { if (text?.trim() && text !== value) set(text.trim()); setText(null) }
  const box = <input aria-label={bare ? label : undefined} value={text ?? value} maxLength={max} onChange={(e) => setText(e.target.value)} onBlur={done} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); done() } }} />
  return bare ? box : <label className="field">{label}{box}</label>
}
/** An event or a counter, and a new one with a name. */
function Named({ ed, kind, label, value, set }: { ed: Ed; kind: 'flag' | 'counter'; label: string; value: string; set: (id: string, world?: (w: World) => World) => void }) {
  const [text, setText] = useState<string | null>(null)
  const ident = useId()
  const add = () => {
    if (!text?.trim()) return setText(null)
    const id = freshId(ed.w, text)
    set(id, (w) => kind === 'flag' ? { ...w, flags: [...w.flags, id] } : { ...w, counters: [...w.counters, id] })
    setText(null)
  }
  if (text !== null) return <span className="ad-new"><input id={ident} autoFocus aria-label={`Name of the new ${kind === 'flag' ? 'event' : 'counter'}`} value={text} maxLength={20} placeholder={kind === 'flag' ? 'Lamp is on' : 'Knocks'} onChange={(e) => setText(e.target.value)}
    onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add() } if (e.key === 'Escape') { e.stopPropagation(); setText(null) } }} /><button type="button" className="btn btn-sm" onClick={add}>Add</button></span>
  return <select aria-label={label} value={value} onChange={(e) => e.target.value === '+' ? setText('') : set(e.target.value)}>
    {!value && <option value="">Choose…</option>}{among(ed.w, kind).map(([v, t]) => <option key={v} value={v}>{t}</option>)}<option value="+">New…</option></select>
}
const possible = (w: World, kind: string) => !kind || kind === 'flag' || kind === 'counter' || among(w, kind as 'item').length > 0

/** Conditions, all of which have to be true. ``put`` gets the new list, and what else changes in the world. */
export function Tests({ ed, tests, put, title = 'Only if' }: { ed: Ed; tests: Test[]; put: (tests: Test[], also?: (w: World) => World) => void; title?: string }) {
  const { w } = ed
  const one = (i: number, v: Partial<Test>, also?: (w: World) => World) => put(tests.map((t, k) => k === i ? { ...t, ...v } : t), also)
  return <fieldset className="ad-list"><legend>{title}</legend>
    {tests.map((t, i) => {
      const kind = testKind(t)
      return <div key={i} className="ad-line" role="group" aria-label={`Condition ${i + 1}: ${sayTest(w, t)}`}>
        <Pick bare label="Condition" value={t.test} options={TESTS.filter(([k, , x]) => k === t.test || possible(w, x)).map(([k, text]) => [k, text])} set={(k) => one(i, testFor(w, k))} />
        {kind === 'flag' || kind === 'counter' ? <Named ed={ed} kind={kind} label="Which" value={t.what} set={(what, also) => one(i, { what }, also)} />
          : <Pick bare label="Which" value={t.what} options={among(w, kind)} set={(what) => one(i, { what, ...(t.test.endsWith('state') && { value: statesOf(w, what)[0][0] }) })} />}
        {t.test.endsWith('state') && <Pick bare label="State" value={String(t.value)} options={statesOf(w, t.what)} set={(value) => one(i, { value })} />}
        {kind === 'counter' && <input type="number" aria-label="Number" min={0} max={99} value={String(t.value)} onChange={(e) => one(i, { value: Math.max(0, Math.min(99, Math.round(Number(e.target.value)))) })} />}
        <button type="button" className="btn btn-sm btn-ghost" aria-label={`Take out condition ${i + 1}`} onClick={() => put(tests.filter((_, k) => k !== i))}>✕</button>
      </div>
    })}
    <button type="button" className="btn btn-sm" disabled={tests.length >= 6} onClick={() => put([...tests, testFor(w, w.items.length ? 'has' : 'visited')])}>Add a condition</button>
  </fieldset>
}

/** Effects in their order. */
export function Deeds({ ed, deeds, put, room, most = 12, talking, entering }: {
  ed: Ed; deeds: Deed[]; put: (deeds: Deed[], also?: (w: World) => World) => void; room?: Room; most?: number; talking?: boolean; entering?: boolean
}) {
  const { w, art } = ed
  const one = (i: number, v: Partial<Deed>, also?: (w: World) => World) => put(deeds.map((d, k) => k === i ? { ...d, ...v } : d), also)
  const swap = (i: number, k: number) => put(deeds.map((d, n) => n === i ? deeds[k] : n === k ? deeds[i] : d))
  return <fieldset className="ad-list"><legend>Then</legend>
    {deeds.map((d, i) => {
      const kind = deedKind(d), there = d.do === 'go' ? w.rooms.find((r) => r.id === d.what) : room
      return <div key={i} className="ad-line" role="group" aria-label={`Effect ${i + 1}: ${sayDeed(w, d)}`}>
        <span className="ad-n">{i + 1}</span>
        <Pick bare label="Effect" value={d.do} options={DEEDS.filter(([k, , x]) => k === d.do || (possible(w, x) || k === 'say') && !(talking && k === 'talk') && !(entering && k === 'go') && !(k === 'walk' && !room)).map(([k, text]) => [k, text])} set={(k) => one(i, deedFor(w, k, room))} />
        {d.do === 'say' ? <><Pick bare label="Who" value={d.what} none="the player thinks" options={among(w, 'person')} set={(what) => one(i, { what })} />
          <Text bare label="What is said" value={d.text} max={400} lines={2} set={(text) => one(i, { text })} /></>
          : kind === 'flag' || kind === 'counter' ? <Named ed={ed} kind={kind} label="Which" value={d.what} set={(what, also) => one(i, { what }, also)} />
            : kind && <Pick bare label="Which" value={d.what} options={among(w, kind as 'item')} set={(what) => one(i, { what, ...(d.do === 'state' && { value: statesOf(w, what)[0][0] }), ...(d.do === 'go' && { at: firstStep(w.rooms.find((r) => r.id === what)!) }) })} />}
        {d.do === 'state' && <>to <Pick bare label="State" value={String(d.value)} options={statesOf(w, d.what)} set={(value) => one(i, { value })} /></>}
        {d.do === 'sound' && <Pick bare label="Sound" value={String(d.value)} options={SOUNDS.map((s) => [s, s])} set={(value) => one(i, { value })} />}
        {d.do === 'add' && <input type="number" aria-label="How much" min={-99} max={99} value={String(d.value)} onChange={(e) => one(i, { value: Math.max(-99, Math.min(99, Math.round(Number(e.target.value)))) })} />}
        {d.do === 'wait' && <Num label="Seconds" value={Number(d.value) / 10} min={0.1} max={5} step={0.1} set={(v) => one(i, { value: Math.round(v * 10) })} />}
        {(d.do === 'go' || d.do === 'walk') && there && <StepPicker art={art} w={w} room={there} value={d.at && { at: d.at, face: 'front' }} label={d.do === 'go' ? 'Arrives at' : 'Walks to'} pick={(at) => one(i, { at })} />}
        <span className="ad-tools">
          <button type="button" className="btn btn-sm btn-ghost" aria-label={`Effect ${i + 1} earlier`} disabled={i === 0} onClick={() => swap(i, i - 1)}>↑</button>
          <button type="button" className="btn btn-sm btn-ghost" aria-label={`Effect ${i + 1} later`} disabled={i === deeds.length - 1} onClick={() => swap(i, i + 1)}>↓</button>
          <button type="button" className="btn btn-sm btn-ghost" aria-label={`Take out effect ${i + 1}`} disabled={!talking && deeds.length === 1} onClick={() => put(deeds.filter((_, k) => k !== i))}>✕</button>
        </span>
      </div>
    })}
    <button type="button" className="btn btn-sm" disabled={deeds.length >= most} onClick={() => {
      const at = deeds.length && LAST.includes(deeds[deeds.length - 1].do) ? deeds.length - 1 : deeds.length // nothing can happen after the last kind
      put([...deeds.slice(0, at), deedFor(w, 'say'), ...deeds.slice(at)])
    }}>Add an effect</button>
  </fieldset>
}
export const VERB_OPTIONS = VERBS.map(([v, t]): [string, string] => [v, t])
export function Tabs({ label, now, options, set }: { label: string; now: string; options: [string, ReactNode][]; set: (v: string) => void }) {
  return <div className="gs-tabs" role="group" aria-label={label}>{options.map(([v, text]) => <button key={v} type="button" className={`btn btn-sm ${v === now ? 'btn-primary' : ''}`} aria-pressed={v === now} onClick={() => set(v)}>{text}</button>)}</div>
}
