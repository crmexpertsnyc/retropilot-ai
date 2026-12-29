import { useEffect, useRef, useState } from 'react'
import {
  MOST, VERBS, addPart, addTalk, among, clues, copyRule, fallback, firstStep, freshId, isFallback, moveRule, nameOf, newRule, putRoom, putThing, rename, sayAction, sayDeed, sayRule, sayTest, sayWhen, spotOf, things, uses, withFallback, without, words,
} from '../services/adventure'
import type { Choice, Face, Item, Part, Rule, StoryState, StoryStep, Talk, Verb, World } from '../services/adventure'
import { errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import { Check, Deeds, NameField, Pick, Tests, Text, VERB_OPTIONS } from './AdventureParts'
import type { Ed } from './AdventureParts'
import { LookForm, Where } from './AdventureRoom'
import { PersonPic, StepPicker } from './RoomCanvas'

const swap = <T,>(many: T[], a: number, b: number) => many.map((x, i) => i === a ? many[b] : i === b ? many[a] : x)
const put1 = <T,>(many: T[], n: number, v: Partial<T>) => many.map((x, i) => i === n ? { ...x, ...v } : x)

// ------------------------------------------------------------------ what happens
/** ``about``: a thing, or a room for what happens when the player comes in. */
export function Rules({ ed, about, setAbout, open, setOpen }: { ed: Ed; about: string; setAbout: (id: string) => void; open: number; setOpen: (n: number) => void }) {
  const { w } = ed
  const room = w.rooms.find((r) => r.id === about), known = about && things(w).some((x) => x.id === about)
  const shown = w.rules.map((r, n) => ({ r, n })).filter(({ r, n }) => (!known || r.what === about || r.other === about) && (n === open || !isFallback(w, n)))
  const never = ed.review?.story?.never ?? []
  const all = things(w)
  return <>
    <div className="gs-form"><label className="field">Show what happens with<select value={room || known ? about : ''} onChange={(e) => { setAbout(e.target.value); setOpen(-1) }}>
      <option value="">everything</option>
      <optgroup label="Things and people">{all.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</optgroup>
      <optgroup label="Coming into a room">{w.rooms.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</optgroup></select></label></div>
    {room ? <Enter ed={ed} room={room.id} open={open} setOpen={setOpen} /> : <>
      <p className="muted small">The first rule that fits an action happens. Looking at things, picking them up and simple answers need no rule: they are with the thing itself.</p>
      <ul className="ad-rules">{shown.map(({ r, n }) => <li key={n}>
        <button type="button" className="ad-rule" aria-expanded={open === n} onClick={() => setOpen(open === n ? -1 : n)}><strong>{sayAction(w, r)}</strong><span>{sayRule(w, r, fallback(w, n))}</span>
          {never.includes(`rules.${n}`) && <span className="gs-warn">No player can bring this about.</span>}</button>
        {open === n && <RuleForm ed={ed} n={n} done={setOpen} />}</li>)}</ul>
      {!shown.length && <p className="muted">No rules yet.</p>}
      <div className="row-actions"><button type="button" className="btn" disabled={!all.length || w.rules.length >= MOST.rules} onClick={() => { ed.set({ ...w, rules: [...w.rules, newRule(known ? about : all[0].id)] }); setOpen(w.rules.length) }}>Add a rule</button></div>
    </>}
  </>
}
function RuleForm({ ed, n, done }: { ed: Ed; n: number; done: (n: number) => void }) {
  const { w } = ed, r = w.rules[n]
  const put = (v: Partial<Rule>, also?: (w: World) => World) => ed.set((x) => { const y = also ? also(x) : x; return { ...y, rules: put1(y.rules, n, v) } }, `rule ${n} ${Object.keys(v)[0]}`)
  const all = things(w).map((x): [string, string] => [x.id, x.name])
  const place = w.rooms.find((x) => x.objects.some((o) => o.id === r.what || o.id === r.other)) ?? w.rooms.find((x) => x.id === w.actors.find((a) => a.id === r.what || a.id === r.other)?.room)
  const alone = w.items.find((i) => i.id === r.what)
  const two = r.verb === 'use' || r.verb === 'give'
  return <div className="ad-panel">
    <div className="gs-form"><Pick label="When the player does" value={r.verb} options={VERB_OPTIONS} set={(v) => put({ verb: v as Verb, ...(v !== 'use' && v !== 'give' && { other: '' }), ...(v === 'give' && { what: w.items[0]?.id ?? r.what, other: r.other || w.actors[0]?.id || '' }) })} />
      <Pick label="With" value={r.what} options={r.verb === 'give' ? among(w, 'item') : all} set={(what) => put({ what })} />
      {two && <Pick label={r.verb === 'give' ? 'To' : 'And'} value={r.other} none={r.verb === 'give' ? undefined : 'nothing else'} options={all.filter(([id]) => id !== r.what)} set={(other) => put({ other })} />}</div>
    {alone && r.verb === 'use' && !r.other && <Check label={`${alone.name} works alone (otherwise the game asks “with what?”, and this never happens while it is carried)`} on={alone.alone} set={(on) => ed.set((x) => putThing<Item>(x, alone.id, (i) => ({ ...i, alone: on })))} />}
    <Tests ed={ed} tests={r.when} put={(when, also) => put({ when }, also)} />
    <Deeds ed={ed} deeds={r.then} room={place} put={(then, also) => put({ then }, also)} />
    <Text label="Otherwise the player reads" hint="The usual line" value={fallback(w, n)} max={400} set={(t) => ed.set((x) => withFallback(x, n, t), `otherwise ${n}`)} />
    <Check label="Only once" on={r.once} set={(once) => put({ once })} />
    <div className="row-actions">
      <button type="button" className="btn btn-sm" onClick={() => ed.set(moveRule(w, n, -1))}>Try it earlier</button><button type="button" className="btn btn-sm" onClick={() => ed.set(moveRule(w, n, 1))}>Try it later</button>
      <button type="button" className="btn btn-sm" disabled={w.rules.length >= MOST.rules} onClick={() => { ed.set(copyRule(w, n)); done(n + 1) }}>Copy</button>
      <button type="button" className="btn btn-sm btn-ghost" onClick={() => { ed.set({ ...w, rules: w.rules.filter((_, i) => i !== n) }); done(-1) }}>Delete this rule</button></div>
  </div>
}
function Enter({ ed, room, open, setOpen }: { ed: Ed; room: string; open: number; setOpen: (n: number) => void }) {
  const { w } = ed, r = w.rooms.find((x) => x.id === room)!
  const all = (enter: Rule[], mark = '', also?: (w: World) => World) => ed.set((x) => putRoom(also ? also(x) : x, room, { enter }), mark)
  return <>
    <p className="muted small">When the player comes into “{r.name}”, the first of these that fits happens.</p>
    <ul className="ad-rules">{r.enter.map((e, n) => {
      const put = (v: Partial<Rule>, also?: (w: World) => World) => all(put1(r.enter, n, v), `enter ${room} ${n} ${Object.keys(v)[0]}`, also)
      return <li key={n}><button type="button" className="ad-rule" aria-expanded={open === n} onClick={() => setOpen(open === n ? -1 : n)}><strong>Coming into {r.name}</strong><span>{sayRule(w, e)}</span></button>
        {open === n && <div className="ad-panel"><Tests ed={ed} tests={e.when} put={(when, also) => put({ when }, also)} /><Deeds ed={ed} deeds={e.then} room={r} entering put={(then, also) => put({ then }, also)} />
          <Check label="Only once" on={e.once} set={(once) => put({ once })} />
          <div className="row-actions"><button type="button" className="btn btn-sm" disabled={!n} onClick={() => { all(swap(r.enter, n, n - 1)); setOpen(n - 1) }}>Try it earlier</button>
            <button type="button" className="btn btn-sm btn-ghost" onClick={() => { all(r.enter.filter((_, i) => i !== n)); setOpen(-1) }}>Delete this rule</button></div></div>}</li>
    })}</ul>
    <button type="button" className="btn" disabled={r.enter.length >= 8} onClick={() => { all([...r.enter, { ...newRule(''), once: true }]); setOpen(r.enter.length) }}>Add something that happens</button>
  </>
}

// ------------------------------------------------------------------ conversations
export function Talks({ ed, at, setAt }: { ed: Ed; at: string; setAt: (id: string) => void }) {
  const { w } = ed
  const [list, setList] = useState(false)
  const t = w.talks.find((x) => x.id === at) ?? w.talks[0]
  const add = () => { const n = addTalk(w, w.actors.find((a) => !a.talk)?.id); ed.set(n.world); setAt(n.id) }
  if (!t) return <><p>No conversations yet. A conversation has parts: somebody says something, and the player chooses an answer.</p><button type="button" className="btn btn-primary" onClick={add}>New conversation</button></>
  const put = (f: (t: Talk) => Talk, mark = '', also?: (w: World) => World) => ed.set((x) => { const y = also ? also(x) : x; return { ...y, talks: y.talks.map((k) => k.id === t.id ? f(k) : k) } }, mark)
  const who = w.actors.filter((a) => a.talk === t.id).map((a) => a.name).join(', ')
  return <>
    <div className="gs-form"><Pick label="Conversation" value={t.id} options={w.talks.map((x) => [x.id, words(x.id)])} set={setAt} />
      <NameField label="Its name" value={words(t.id)} max={20} set={(name) => { const next = rename(w, t.id, name); setAt(next.talks[w.talks.indexOf(t)].id); ed.set(next) }} /></div>
    <p className="muted small">{who ? `With ${who}.` : 'Nobody has this conversation yet. Choose it for a person, or begin it with a rule.'}</p>
    <div className="row-actions"><button type="button" className="btn btn-sm" disabled={w.talks.length >= MOST.talks} onClick={add}>New conversation</button>
      <button type="button" className="btn btn-sm" aria-pressed={list} onClick={() => setList(!list)}>{list ? 'Change it' : 'Show as a list'}</button>
      <button type="button" className="btn btn-sm" onClick={() => ed.test({ vars: {}, room: w.actors.find((a) => a.talk === t.id)?.room ?? w.room, node: [t.id, t.nodes[0].id], say: true })}>Try this conversation</button>
      <button type="button" className="btn btn-sm btn-ghost" onClick={() => ed.drop(t.id)}>Delete this conversation</button></div>
    {list ? <ol>{t.nodes.map((n, i) => <li key={n.id}>{n.who ? `${nameOf(w, n.who)}: ` : ''}“{n.say}”
      {n.choices.length > 0 && <ul>{n.choices.map((c, k) => <li key={k}>“{c.say}” {[sayWhen(w, c.when).replace('If', 'only if'), ...c.then.map((d) => sayDeed(w, d)), c.once ? 'only once' : ''].filter(Boolean).map((x) => `· ${x} `).join('')}
        → {c.to ? `part ${t.nodes.findIndex((x) => x.id === c.to) + 1}` : 'the end'}</li>)}</ul>}{!n.choices.length && ' → the end'}{i > 0 && !t.nodes.some((x) => x.choices.some((c) => c.to === n.id)) && <span className="gs-warn"> Nothing leads here.</span>}</li>)}</ol>
      : t.nodes.map((n, i) => <PartForm key={n.id} ed={ed} t={t} n={n} i={i} put={put} />)}
    {!list && <button type="button" className="btn" disabled={t.nodes.length >= MOST.parts} onClick={() => put((x) => addPart(x).talk)}>Add a part</button>}
  </>
}
type PutTalk = (f: (t: Talk) => Talk, mark?: string, also?: (w: World) => World) => void
function PartForm({ ed, t, n, i, put }: { ed: Ed; t: Talk; n: Part; i: number; put: PutTalk }) {
  const { w } = ed
  const node = (v: Partial<Part>, mark = '', also?: (w: World) => World) => put((x) => ({ ...x, nodes: put1(x.nodes, i, v) }), mark && `${t.id} ${n.id} ${mark}`, also)
  const choice = (k: number, v: Partial<Choice>, also?: (w: World) => World) => node({ choices: put1(n.choices, k, v) }, `${k} ${Object.keys(v)[0]}`, also)
  const room = w.rooms.find((r) => r.id === w.actors.find((a) => a.id === n.who || a.talk === t.id)?.room)
  return <section className="ad-panel" aria-label={`Part ${i + 1}`}>
    <header className="card-head"><h3>Part {i + 1}{i === 0 && ', the beginning'}</h3>{i > 0 && <button type="button" className="btn btn-sm btn-ghost" onClick={() => put((x) => ({ ...x, nodes: x.nodes.filter((y) => y.id !== n.id).map((y) => ({ ...y, choices: y.choices.map((c) => c.to === n.id ? { ...c, to: '' } : c) })) }))}>Delete part {i + 1}</button>}</header>
    <Pick label="Who speaks" value={n.who} none="Nobody, only text" options={among(w, 'person')} set={(who) => node({ who })} />
    <Text label="Says" value={n.say} max={400} lines={2} set={(say) => node({ say }, 'say')} />
    {n.choices.map((c, k) => <div key={k} className="ad-choice" role="group" aria-label={`Answer ${k + 1}`}>
      <div className="gs-form"><Text label={`Answer ${k + 1}`} value={c.say} max={36} set={(say) => choice(k, { say })} />
        <label className="field">Then comes<select value={c.to} onChange={(e) => {
          if (e.target.value !== '+') return choice(k, { to: e.target.value })
          put((x) => { const made = addPart(x); return { ...made.talk, nodes: put1(made.talk.nodes, i, { choices: put1(n.choices, k, { to: made.id }) }) } })
        }}><option value="">the end of the conversation</option>{t.nodes.map((x, j) => <option key={x.id} value={x.id}>Part {j + 1}: {x.say.slice(0, 30)}</option>)}{t.nodes.length < MOST.parts && <option value="+">a new part</option>}</select></label></div>
      <details open={c.when.length + c.then.length > 0 || c.once || undefined}><summary>Conditions and effects</summary>
        <Tests ed={ed} title="Offered only if" tests={c.when} put={(when, also) => choice(k, { when }, also)} />
        <Deeds ed={ed} talking most={10} room={room} deeds={c.then} put={(then, also) => choice(k, { then }, also)} />
        <Check label="Offered only until it was chosen once" on={c.once} set={(once) => choice(k, { once })} /></details>
      <div className="row-actions"><button type="button" className="btn btn-sm btn-ghost" disabled={!k} aria-label={`Answer ${k + 1} earlier`} onClick={() => node({ choices: swap(n.choices, k, k - 1) })}>↑</button>
        <button type="button" className="btn btn-sm btn-ghost" onClick={() => node({ choices: n.choices.filter((_, j) => j !== k) })}>Delete answer {k + 1}</button></div>
    </div>)}
    <button type="button" className="btn btn-sm" disabled={n.choices.length >= 6} onClick={() => node({ choices: [...n.choices, { say: 'New answer', when: [], then: [], to: '', once: false }] })}>Add an answer</button>
  </section>
}

// ------------------------------------------------------------------ the story as a whole
export function Story({ ed }: { ed: Ed }) {
  const { w, art } = ed
  const start = w.rooms.find((r) => r.id === w.room)!, story = ed.review?.story
  const list = clues(w)
  const names = (kind: 'flags' | 'counters', one: string, title: string, about: string) => <fieldset className="ad-list"><legend>{title}</legend><p className="muted small">{about}</p>
    {w[kind].map((f) => <div key={f} className="ad-line"><NameField bare label={`Name of the ${one}`} value={words(f)} max={20} set={(name) => ed.set((x) => rename(x, f, name))} />
      <span className="muted small">used {uses(w, f).length} times</span><button type="button" className="btn btn-sm btn-ghost" aria-label={`Delete ${words(f)}`} onClick={() => ed.drop(f)}>✕</button></div>)}
    <button type="button" className="btn btn-sm" disabled={w[kind].length >= MOST[kind]} onClick={() => ed.set({ ...w, [kind]: [...w[kind], freshId(w, one)] })}>Add {one === 'event' ? 'an' : 'a'} {one}</button></fieldset>
  return <>
    <Text label="What the player reads at the beginning" value={w.intro} max={400} lines={3} set={(intro) => ed.set((x) => ({ ...x, intro }), 'intro')} />
    <h3>The beginning</h3>
    <div className="gs-form"><Pick label="The game begins in" value={w.room} options={w.rooms.map((r) => [r.id, r.name])} set={(room) => ed.set((x) => ({ ...x, room, place: { at: firstStep(x.rooms.find((r) => r.id === room)!), face: 'front' } }))} />
      <StepPicker art={art} w={w} room={start} value={w.place} label="The player stands at" pick={(at) => ed.set((x) => ({ ...x, place: { ...x.place, at } }))} />
      <Pick label="Looking" value={w.place.face} options={[['right', 'right'], ['left', 'left'], ['front', 'to the front']]} set={(face) => ed.set((x) => ({ ...x, place: { ...x.place, face: face as Face } }))} /></div>
    <h4>The player</h4>
    <div className="gs-draw"><PersonPic art={art} who={w.hero} walks /><LookForm art={art} who={w.hero} put={(v) => ed.set((x) => ({ ...x, hero: { ...x.hero, ...v } }))} /></div>
    <h3>Endings</h3>
    {w.endings.map((e, i) => {
      const put = (v: Partial<typeof e>) => ed.set((x) => ({ ...x, endings: put1(x.endings, i, v) }), `ending ${i} ${Object.keys(v)[0]}`)
      const by = uses(w, e.id), reached = story?.endings.find((x) => x.id === e.id)
      return <section key={e.id} className="ad-panel" aria-label={e.title}><Text label="Title" value={e.title} max={30} set={(title) => put({ title })} /><Text label="Text" value={e.text} max={400} lines={2} set={(text) => put({ text })} />
        <Check label="A good ending" on={e.good} set={(good) => put({ good })} />
        {!by.length && <p className="gs-warn">Nothing leads to this ending yet. Add the effect “End the game with” to a rule or an answer.</p>}
        {by.length > 0 && story && !reached && <><p className="gs-warn">No player can reach it. It waits for:</p><ul>{by.map((x) => <li key={x}>{x}</li>)}</ul></>}
        {reached && <p className="muted small">It can be reached in {reached.way.length} steps.</p>}
        <button type="button" className="btn btn-sm btn-ghost" disabled={w.endings.length === 1} onClick={() => ed.drop(e.id)}>Delete this ending</button></section>
    })}
    <button type="button" className="btn btn-sm" disabled={w.endings.length >= MOST.endings} onClick={() => ed.set({ ...w, endings: [...w.endings, { id: freshId(w, 'ending'), title: 'Another ending', text: '', good: true }] })}>Add an ending</button>
    <h3>What depends on what</h3>
    <p className="muted small">Everything a rule, a door or an answer asks for, where the player gets it, and what it is good for.</p>
    {list.length ? <div className="table-wrap"><table><thead><tr><th>Needed</th><th>Comes from</th><th>Is needed for</th></tr></thead><tbody>
      {list.map((c) => <tr key={c.id}><th scope="row">{c.name}</th><td>{c.from.length ? c.from.map((x) => <div key={x}>{x}</div>) : <span className={c.id.includes('=') ? 'muted' : 'gs-warn'}>{c.id.includes('=') ? 'only as it is at the beginning' : 'nowhere'}</span>}</td><td>{c.needs.length ? c.needs.map((x) => <div key={x}>{x}</div>) : <span className="muted">nothing</span>}</td></tr>)}</tbody></table></div> : <p className="muted">Nothing yet.</p>}
    <h3>Hints</h3>
    <p className="muted small">Hints are your choice. A player only sees one when asking for it, first the first line, then the next. The first hint whose conditions fit is used.</p>
    {w.hints.map((h, i) => {
      const put = (v: Partial<typeof h>, mark = '', also?: (w: World) => World) => ed.set((x) => { const y = also ? also(x) : x; return { ...y, hints: put1(y.hints, i, v) } }, mark && `hint ${i} ${mark}`)
      return <section key={i} className="ad-panel" aria-label={`Hint ${i + 1}`}><Tests ed={ed} title="For players when" tests={h.when} put={(when, also) => put({ when }, '', also)} />
        {h.lines.map((l, k) => <Text key={k} label={['A nudge', 'More', 'Nearly the answer'][k]} value={l} max={400} set={(t) => put({ lines: h.lines.map((x, j) => j === k ? t : x) }, `line ${k}`)} />)}
        <div className="row-actions"><button type="button" className="btn btn-sm" disabled={h.lines.length >= 3} onClick={() => put({ lines: [...h.lines, 'Another line.'] })}>Add a line</button>
          <button type="button" className="btn btn-sm" disabled={h.lines.length === 1} onClick={() => put({ lines: h.lines.slice(0, -1) })}>Take out the last line</button>
          <button type="button" className="btn btn-sm" disabled={!i} onClick={() => ed.set({ ...w, hints: swap(w.hints, i, i - 1) })}>Earlier</button>
          <button type="button" className="btn btn-sm btn-ghost" onClick={() => ed.set({ ...w, hints: w.hints.filter((_, k) => k !== i) })}>Delete this hint</button></div></section>
    })}
    <button type="button" className="btn btn-sm" disabled={w.hints.length >= 24} onClick={() => ed.set({ ...w, hints: [...w.hints, { when: [], lines: ['Look around again.'] }] })}>Add a hint</button>
    {names('flags', 'event', 'Events', 'Something the game remembers, for example that a lamp is on.')}
    {names('counters', 'counter', 'Counters', 'A number from 0 to 99.')}
    <fieldset className="ad-list"><legend>Things to carry</legend>{w.items.map((i) => <div key={i.id} className="ad-line"><strong>{i.name}</strong><Where ed={ed} i={i} />
      <button type="button" className="btn btn-sm" onClick={() => ed.go({ tab: 'rules', id: i.id })}>What happens with it</button><button type="button" className="btn btn-sm btn-ghost" onClick={() => ed.drop(i.id)}>Delete {i.name}</button></div>)}{!w.items.length && <p className="muted">Nothing yet. Add it in a room.</p>}</fieldset>
    <details><summary>Usual lines when nothing else fits</summary>{VERBS.map(([v, t]) => <Text key={v} label={t} value={w.lines[v] ?? ''} hint="The usual line" max={400} set={(x) => ed.set((y) => ({ ...y, lines: without(y.lines, v, x) }), `line ${v}`)} />)}</details>
  </>
}

// ------------------------------------------------------------------ testing
interface Log { did: string; said: StoryStep['said']; changed: string[]; looked: string[] }
/** What a value in the memory of the game means. */
const valueOf = (w: World, name: string, n: number): string => {
  const o = w.rooms.flatMap((r) => r.objects).find((x) => x.id === name)
  if (o) return n ? words(Object.keys(o.states)[n - 1] ?? '') : 'Gone'
  if (w.items.some((i) => i.id === name)) return ['nowhere', 'carried', 'in its room'][n]
  if (w.counters.includes(name)) return String(n)
  return w.rooms.some((r) => r.id === name) ? (n ? 'been there' : 'not yet') : w.actors.some((a) => a.id === name) ? (n ? 'there' : 'not there') : n ? 'yes' : 'no'
}
const labelOf = (w: World, name: string) => name.startsWith('once:') ? 'Happened once' : nameOf(w, name)
/** The conditions behind the place in the data that the server looked at. */
function testsAt(w: World, source: string) {
  const [kind, a, b, , k] = source.split('.')
  if (kind === 'rules') { const r = w.rules[Number(a)]; return { title: sayAction(w, r), when: r.when } }
  if (kind === 'talks') { const c = w.talks.find((t) => t.id === a)?.nodes.find((n) => n.id === b)?.choices[Number(k)]; return { title: `“${c?.say}”`, when: c?.when ?? [] } }
  if (kind === 'rooms' && b === 'objects') { const o = things(w).find((x) => x.id === source.split('.')[3]); return { title: `Way ${o?.name}`, when: o && 'when' in o ? o.when : [] } }
  return { title: '', when: [] }
}
export interface Given { room: string; vars: Record<string, number> }
export function TestDesk({ ed, id, start, setStart, given, setGiven, play }: {
  ed: Ed; id: string; start: StoryState | null; setStart: (s: StoryState | null) => void; given: Given; setGiven: (g: Given) => void; play?: (from: Given | null) => void
}) {
  const { w, review } = ed
  const [now, setNow] = useState<StoryStep | null>(null), [log, setLog] = useState<Log[]>([]), [problem, setProblem] = useState('')
  const [verb, setVerb] = useState<Verb>('look'), [first, setFirst] = useState(''), [spoil, setSpoil] = useState(false)
  const [injected, setInjected] = useState(false)
  const made = useRef<World | null>(null), asked = useRef(0)
  const faults = [...review?.faults ?? [], ...review?.story?.findings ?? []], bad = !review || review.faults.length > 0
  const told = (r: StoryStep, did: string): Log => ({
    did, said: r.said, changed: r.changed.map((c) => `${labelOf(w, c.name)}: ${valueOf(w, c.name, c.from)} → ${valueOf(w, c.name, c.to)}`),
    looked: r.looked.map((l) => { const { title, when } = testsAt(w, l.source); const no = when.filter((_, i) => !l.fits[i]); return no.length ? `${title} did not happen: it is not true that ${no.map((t) => sayTest(w, t)).join(', and that ')}` : '' }).filter(Boolean),
  })
  const go = async (state: StoryState | null, did: string, move?: (string | number)[], fresh = false) => {
    const mine = ++asked.current
    try {
      const r = await gameStudio.step(id, w, state, move)
      if (mine !== asked.current) return
      setProblem(''); setNow(r); made.current = w; setFirst('')
      setLog((l) => [told(r, did), ...fresh ? [] : l].slice(0, 60))
    } catch (e) { if (mine === asked.current) setProblem(errorMessage(e)) }
  }
  const goRef = useRef(go)
  useEffect(() => { goRef.current = go })
  // another part of the editor asked for a test from a certain place
  useEffect(() => { if (start && !bad) { setInjected(true); void goRef.current(start, 'Began at this place', undefined, true); setStart(null) } }, [start, bad, setStart])
  const act = (thing: string) => {
    if (!now) return
    const t = now.things.find((x) => x.id === thing)!
    if (!first && (verb === 'give' || verb === 'use' && t.pairs)) return setFirst(thing)
    void go(now.state, sayAction(w, { verb, what: first || thing, other: first ? thing : '' }), first ? [verb, first, thing] : [verb, thing])
  }
  const parts = Object.entries(review?.sizes?.parts ?? {}).sort((a, b) => b[1] - a[1])
  const room = w.rooms.find((r) => r.id === now?.state.room)
  const choices = (id: string): [string, string][] => {
    const o = w.rooms.flatMap((r) => r.objects).find((x) => x.id === id), i = w.items.find((x) => x.id === id)
    const n = o ? Object.keys(o.states).length + 1 : i ? (i.room ? 3 : 2) : 2
    return Array.from({ length: n }, (_, k) => [String(k), valueOf(w, id, k)])
  }
  const setVar = (id: string, v: string) => { const vars = { ...given.vars }; if (v === '') delete vars[id]; else vars[id] = Number(v); setGiven({ ...given, vars }) }
  const group = (title: string, ids: string[]) => ids.length > 0 && <fieldset className="ad-list"><legend>{title}</legend><div className="gs-form">{ids.map((x) => w.counters.includes(x)
    ? <label key={x} className="field">{nameOf(w, x)}<input type="number" min={0} max={99} value={given.vars[x] ?? ''} placeholder="0" onChange={(e) => setVar(x, e.target.value && String(Math.max(0, Math.min(99, Math.round(Number(e.target.value))))))} /></label>
    : <Pick key={x} label={nameOf(w, x)} value={x in given.vars ? String(given.vars[x]) : ''} none="as in the game" options={choices(x)} set={(v) => setVar(x, v)} />)}</div></fieldset>
  const changed = Object.keys(given.vars).length
  return <>
    <h3>Is it right?</h3>
    {!review && <p className="muted">Looking…</p>}
    {review && !faults.length && <p role="status">{review.story?.verdict === 'solvable' ? `Yes. The story can be finished: ${review.story.states.toLocaleString()} situations were tried, and none is a dead end.` : review.story?.verdict === 'inconclusive' ? 'Nothing wrong was found, but the story has too many situations to try them all. Play it through yourself.' : 'Every part exists, but no player can finish the story yet.'}</p>}
    {faults.length > 0 && <ul className="pane-list">{faults.map((f, i) => <li key={i}><span className="gs-grow"><strong>{f.message}.</strong> <span className="muted">{f.fix}.</span></span><button type="button" className="btn btn-sm" onClick={() => ed.go(spotOf(w, f.where))}>Show</button></li>)}</ul>}
    {review?.story && review.story.endings.length > 0 && <><Check label="Show me the solutions" on={spoil} set={setSpoil} />
      {spoil && review.story.endings.map((e) => <details key={e.id} open><summary>{e.title}</summary><ol>{e.way.map((x, i) => <li key={i}>{x}</li>)}</ol></details>)}</>}
    {review?.sizes && <details><summary>Room on the C64: {Math.round(review.sizes.bytes / review.sizes.most_bytes * 100)} % used</summary><p>{review.sizes.bytes.toLocaleString()} of {review.sizes.most_bytes.toLocaleString()} bytes, {review.sizes.variables} of {review.sizes.most_variables} things to remember. {review.sizes.code ? `A code to go on another day has ${review.sizes.code} signs.` : 'There is too much to remember for a code: players can’t go on another day.'}</p><ul>{parts.map(([k, n]) => <li key={k}>{words(k)}: {n.toLocaleString()} bytes</li>)}</ul></details>}

    <h3>Play it on the C64</h3>
    {play ? <div className="row-actions"><button type="button" className="btn btn-primary" disabled={bad} onClick={() => play(null)}>Play the whole game</button><span className="muted small">From the beginning, as a player gets it.</span></div> : <p className="muted">The emulator is not part of this edition.</p>}
    <details open={changed > 0 || undefined}><summary>Begin somewhere else</summary>
      <p className="gs-test" role="note"><strong>Only for testing.</strong> What you set here is never saved and never gets into the game you release.</p>
      <Pick label="Begin in" value={given.room} options={w.rooms.map((r) => [r.id, r.name])} set={(room) => setGiven({ ...given, room })} />
      {group('Things to carry', w.items.map((i) => i.id))}{group('Things in rooms', w.rooms.flatMap((r) => r.objects).filter((o) => Object.keys(o.states).length > 1 || o.state === 'gone').map((o) => o.id))}
      {group('People', w.actors.map((a) => a.id))}{group('Events', w.flags)}{group('Counters', w.counters)}
      <div className="row-actions">{play && <button type="button" className="btn" disabled={bad} onClick={() => play(given)}>Try this room on the C64</button>}
        <button type="button" className="btn" disabled={bad} onClick={() => { setInjected(true); void go({ vars: given.vars, room: given.room, arrive: true }, 'Began at this place', undefined, true) }}>Try the story from here</button>
        <button type="button" className="btn btn-ghost" disabled={!changed} onClick={() => setGiven({ ...given, vars: {} })}>Set all back</button></div>
    </details>

    <h3>Try the story here</h3>
    <p className="muted small">Step by step, without pictures and walking. It shows what the game remembers and why something did not happen.</p>
    <button type="button" className="btn" disabled={bad} onClick={() => { setInjected(false); void go(null, 'The beginning', undefined, true) }}>{now ? 'Again from the beginning' : 'Begin'}</button>
    {bad && review && <p className="muted small">First repair what is listed above.</p>}
    {problem && <p role="alert">{problem}</p>}
    {now && <section className="ad-panel" aria-label="Trying the story">
      {injected && <p className="gs-test"><strong>Test with changed values.</strong> This is not a play through from the beginning.</p>}
      {made.current !== w && <p className="gs-warn">You changed the game since then. Begin again to be sure.</p>}
      <p>In <strong>{room?.name ?? '…'}</strong></p>
      {now.ending ? <p role="status"><strong>{now.ending.title}</strong> {now.ending.text}</p>
        : now.answers.length > 0 ? <div role="group" aria-label="Answers"><ul className="pane-list">{now.answers.map((a) => <li key={a.n}><button type="button" className="btn" disabled={!a.ok} onClick={() => void go(now.state, `“${a.say}”`, ['say', a.n])}>{a.say}</button>
          {!a.ok && <span className="muted small">Not offered: it is not true that {(testsAt(w, `talks.${now.state.node![0]}.${now.state.node![1]}.choices.${a.n}`).when.filter((_, i) => !a.fits[i]).map((t) => sayTest(w, t)).join(', and that ')) || 'it was not chosen yet'}.</span>}</li>)}</ul></div>
          : <><div className="gs-tabs" role="group" aria-label="Action">{VERBS.map(([v, t]) => <button key={v} type="button" className={`btn btn-sm ${v === verb ? 'btn-primary' : ''}`} aria-pressed={v === verb} onClick={() => { setVerb(v); setFirst('') }}>{t}</button>)}</div>
            <p aria-live="polite">{sayAction(w, { verb, what: first || '', other: '' })}{first ? (verb === 'give' ? ' to …' : ' with …') : ''}</p>
            <div className="row-actions">{now.things.map((t) => <button key={t.id} type="button" className="btn btn-sm" disabled={t.id === first} onClick={() => act(t.id)}>{t.name}{t.carried && ' (carried)'}</button>)}</div></>}
      <details><summary>What the game remembers</summary><ul className="ad-vars">{Object.entries(now.state.vars).filter(([k]) => !k.startsWith('once:')).map(([k, v]) => <li key={k}>{nameOf(w, k)}: <strong>{valueOf(w, k, v)}</strong></li>)}</ul></details>
      <h4>What happened</h4>
      <ol className="ad-log" aria-live="polite">{log.map((l, i) => <li key={log.length - i}><strong>{l.did}</strong>{l.said.map((s, k) => <p key={k}>{s.who && `${s.who}: `}“{s.text}”</p>)}{l.changed.map((c) => <p key={c} className="muted small">{c}</p>)}{l.looked.map((c) => <p key={c} className="gs-warn small">{c}.</p>)}</li>)}</ol>
    </section>}
  </>
}
