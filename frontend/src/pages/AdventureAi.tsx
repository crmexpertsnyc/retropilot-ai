import { useCallback, useEffect, useState } from 'react'
import { toggled } from '../services/adventure'
import type { World } from '../services/adventure'
import { errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import type { Effect, Outline, Proposal, ProposalHead, StudioOverview } from '../services/gameStudio'

const SCENES = ['room', 'office', 'hall', 'workshop', 'cabin', 'cellar', 'street', 'pier', 'garden', 'beach']
const STATES: Record<string, string> = {
  working: 'working', outlined: 'outline to look at', question: 'asks something', answered: 'answered', ready: 'to look at', failed: 'did not work', stopped: 'stopped', accepted: 'accepted', rejected: 'put aside',
}
const VERDICT: Record<string, string> = { solvable: 'can be finished, and nobody gets stuck', broken: 'can’t be finished from everywhere yet', inconclusive: 'has too many states to check them all' }

/** Writing with a model. Everything here is a suggestion until a person accepts it, and accepting it adds a version. */
export function AdventureAi({ id, version, ai, blocked, busy, play, accept }: {
  id: string; version: number; ai: StudioOverview['ai']; blocked: boolean; busy: boolean
  play?: (world: World, level: number, given: null, name: string) => void; accept: (proposal: string, changes: number[] | null) => Promise<void>
}) {
  const [list, setList] = useState<ProposalHead[]>([]), [p, setP] = useState<Proposal | null>(null)
  const [text, setText] = useState(''), [problem, setProblem] = useState(''), [waits, setWaits] = useState(false)
  const load = useCallback(async (which?: string) => {
    const all = await gameStudio.proposals(id)
    setList(all)
    const open = which ?? all.find((x) => ['working', 'outlined', 'question', 'ready'].includes(x.state))?.id
    if (open) setP(await gameStudio.proposal(id, open))
  }, [id])
  useEffect(() => { load().catch((e) => setProblem(errorMessage(e))) }, [load])
  const working = p?.state === 'working', now = p?.id
  useEffect(() => {
    if (!working || !now) return
    let off = false
    const t = window.setInterval(() => void gameStudio.proposal(id, now).then((x) => { if (off) return; setP(x); if (x.state !== 'working') void load(x.id) }, (e) => { if (!off) setProblem(errorMessage(e)) }), 1000)
    return () => { off = true; window.clearInterval(t) }
  }, [working, now, id, load])
  const run = async (job: () => Promise<unknown>) => { setWaits(true); setProblem(''); try { await job() } catch (e) { setProblem(errorMessage(e)) } finally { setWaits(false) } }
  const ask = (body: Parameters<typeof gameStudio.propose>[1]) => run(async () => { const x = await gameStudio.propose(id, body); setP(x); setText(''); setList(await gameStudio.proposals(id)) })
  const off = busy || waits || working
  if (!ai.usable && !list.length) return <p className="muted">{ai.offline ? 'Offline mode is on, and your AI model is on the internet. You can switch it off in Settings, Internet.' : ai.configured ? 'Your AI model is on the internet, and the studio may not send texts there. You can allow it in the settings of the Game Studio.' : 'No AI model is set up. You can add one in the settings under “AI assistant”.'} Everything in the editor works without it.</p>
  return <div className="ad-ai">
    <p className="muted small">The AI only suggests. You see every change before it is used, and accepting adds a version you can go back from.{!ai.local && ' Your text and the story of this game are sent to the internet and cost a little. Your own pictures and your name are not sent.'}</p>
    <label className="field">What should the AI do?
      <textarea rows={3} maxLength={30000} value={text} placeholder="Make the guard less helpful. Or ask: why can’t the door be opened?" onChange={(e) => setText(e.target.value)} /></label>
    <div className="row-actions">
      <button type="button" className="btn btn-primary" disabled={off || !ai.usable || text.trim().length < 3} onClick={() => void ask({ text })}>Suggest changes or answer</button>
      <button type="button" className="btn" disabled={off || !ai.usable || text.trim().length < 3} onClick={() => void ask({ text, kind: 'outline' })}>Plan a new story</button>
      <button type="button" className="btn btn-ghost" disabled={off || !ai.usable || text.trim().length < 3} onClick={() => void ask({ text, kind: 'whole' })}>Plan and write it all</button>
    </div>
    {problem && <p className="gs-warn" role="alert">{problem}</p>}
    {p && <section className="ad-ai-now" aria-label="Suggestion" aria-live="polite">
      <p><strong>{p.text.length > 160 ? `${p.text.slice(0, 157)}…` : p.text}</strong> <span className="badge badge-unknown">{STATES[p.state]}</span> <span className="muted small">{p.by.model}{p.usd > 0 && `, about $${p.usd.toFixed(3)}`}</span></p>
      {p.state === 'working' && <><p role="status">{p.steps.length ? `Working on: ${p.steps[p.steps.length - 1].what}` : 'Beginning'}…</p>
        <button type="button" className="btn btn-danger btn-sm" disabled={waits} onClick={() => void run(async () => { setP(await gameStudio.decide(id, p.id, 'stop')); await load(p.id) })}>Stop</button></>}
      {p.why && <p className="gs-warn">{p.why}</p>}
      {p.answer && <p>{p.answer}</p>}
      {p.notes.length > 0 && <ul className="small">{p.notes.map((n) => <li key={n}>{n}</li>)}</ul>}
      {p.state === 'question' && <Question key={p.id} p={p} off={off} say={(answer) => void ask({ text: answer, kind: 'change', after: p.id })} />}
      {p.state === 'outlined' && p.outline && <Plan key={p.id} from={p.outline} off={off} write={(outline) => void ask({ text: p.text, kind: 'draft', outline })} />}
      {(p.state === 'ready' || p.design && ['stopped', 'failed'].includes(p.state)) && <Choose key={p.id} id={id} p={p} version={version} blocked={blocked} off={off} play={play}
        take={(changes) => void run(async () => { await accept(p.id, changes); await load(p.id) })} fit={() => void run(async () => { const x = await gameStudio.decide(id, p.id, 'fit'); setP(x); setList(await gameStudio.proposals(id)) })} />}
      {['ready', 'outlined', 'question'].includes(p.state) && <button type="button" className="btn btn-sm btn-ghost" disabled={off} onClick={() => void run(async () => { setP(await gameStudio.decide(id, p.id, 'reject')); await load(p.id) })}>Put aside</button>}
    </section>}
    {list.length > 1 && <details><summary>Earlier suggestions</summary><ul className="pane-list">{list.map((x) => <li key={x.id}>
      <button type="button" className="btn btn-ghost btn-sm grow" disabled={working} aria-current={x.id === now} onClick={() => void run(async () => setP(await gameStudio.proposal(id, x.id)))}>{x.text.slice(0, 80)}</button><span className="muted small">{STATES[x.state]}</span></li>)}</ul></details>}
  </div>
}

function Question({ p, off, say }: { p: Proposal; off: boolean; say: (answer: string) => void }) {
  const [own, setOwn] = useState('')
  return <form onSubmit={(e) => { e.preventDefault(); say(own) }}>
    <p>{p.question}</p>
    <div className="row-actions">{p.options?.map((o) => <button key={o} type="button" className="btn" disabled={off} onClick={() => say(o)}>{o}</button>)}</div>
    <label className="field">Or in your words<input value={own} maxLength={1000} onChange={(e) => setOwn(e.target.value)} /></label>
    <button className="btn" disabled={off || own.trim().length < 3}>Answer</button>
  </form>
}

function Plan({ from, off, write }: { from: Outline; off: boolean; write: (outline: Outline) => void }) {
  const [o, setO] = useState(from)
  type Lists = 'rooms' | 'people' | 'things' | 'items' | 'steps' | 'endings'
  const put = (k: Lists, n: number, v: Record<string, string>) => setO({ ...o, [k]: (o[k] as object[]).map((x, i) => i === n ? { ...x, ...v } : x) })
  const name = (x: string) => [...o.rooms, ...o.people, ...o.things, ...o.items].find((y) => y.id === x)?.name ?? x
  const lines = (k: 'rooms' | 'people' | 'things' | 'items', title: string, most: number) => o[k].length > 0 && <fieldset><legend>{title}</legend>{o[k].map((x, n) => <div key={x.id} className="ad-ai-row">
    <label className="field">Name<input value={x.name} maxLength={most} onChange={(e) => put(k, n, { name: e.target.value })} /></label>
    <label className="field grow">What it is like<input value={x.about} maxLength={300} onChange={(e) => put(k, n, { about: e.target.value })} /></label>
    {'scene' in x && <label className="field">Scene<select value={x.scene} onChange={(e) => put(k, n, { scene: e.target.value })}>{SCENES.map((s) => <option key={s}>{s}</option>)}</select></label>}
    {'room' in x && <span className="muted small">{x.room ? name(x.room) : 'the player gets it'}</span>}</div>)}</fieldset>
  return <div>
    <p>This is the plan. Change it here, or go on. The puzzles were checked: every ending can be reached, and nobody gets stuck.</p>
    <div className="ad-ai-row"><label className="field">Title<input value={o.title} maxLength={21} onChange={(e) => setO({ ...o, title: e.target.value })} /></label>
      <label className="field grow">Line below the title<input value={o.tagline} maxLength={32} onChange={(e) => setO({ ...o, tagline: e.target.value })} /></label>
      <label className="field grow">Tone<input value={o.tone} maxLength={120} onChange={(e) => setO({ ...o, tone: e.target.value })} /></label></div>
    <label className="field">The beginning<textarea rows={2} value={o.premise} maxLength={400} onChange={(e) => setO({ ...o, premise: e.target.value })} /></label>
    {lines('rooms', 'Rooms', 24)}{lines('people', 'People', 16)}{lines('things', 'Things', 16)}{lines('items', 'Things to carry', 11)}
    <fieldset><legend>What the player does</legend><ol>{o.steps.map((s, n) => <li key={s.id}><label className="field">{`${s.how} ${name(s.on)}${s.item ? ` with ${name(s.item)}` : ''}`}<input value={s.about} maxLength={300} onChange={(e) => put('steps', n, { about: e.target.value })} /></label>
      {(s.gives || s.ends) && <span className="muted small">{s.gives && `gives ${name(s.gives)}`}{s.gives && s.ends && ', '}{s.ends && `ends the game: ${o.endings.find((x) => x.id === s.ends)?.title}`}</span>}</li>)}</ol></fieldset>
    <fieldset><legend>Endings</legend>{o.endings.map((x, n) => <div key={x.id} className="ad-ai-row"><label className="field">Title<input value={x.title} maxLength={30} onChange={(e) => put('endings', n, { title: e.target.value })} /></label>
      <label className="field grow">What happens<input value={x.about} maxLength={300} onChange={(e) => put('endings', n, { about: e.target.value })} /></label></div>)}</fieldset>
    {o.assumed.length > 0 && <><p>Decided for you:</p><ul className="small">{o.assumed.map((x) => <li key={x}>{x}</li>)}</ul></>}
    <button type="button" className="btn btn-primary" disabled={off} onClick={() => write(o)}>Write the story from this plan</button>
  </div>
}

function Choose({ id, p, version, blocked, off, play, take, fit }: {
  id: string; p: Proposal; version: number; blocked: boolean; off: boolean; play?: (world: World, level: number, given: null, name: string) => void
  take: (changes: number[] | null) => void; fit: () => void
}) {
  const all = p.changes ?? []
  const [on, setOn] = useState(() => all.map((c) => c.n)), [effect, setEffect] = useState<Effect | null>(p.effect ?? null), [world, setWorld] = useState<World | null>(null), [problem, setProblem] = useState('')
  const whole = !p.changes, key = on.join()
  useEffect(() => {
    let gone = false
    if (whole || key) gameStudio.lookAt(id, p.id, whole ? null : key.split(',').map(Number)).then((r) => { if (!gone) { setEffect(r.effect); setWorld(r.design.world as World); setProblem('') } }, (e) => { if (!gone) { setProblem(errorMessage(e)); setWorld(null) } })
    return () => { gone = true }
  }, [id, p.id, whole, key])
  const stale = p.base !== version, empty = !whole && !on.length
  return <div>
    {whole && <p>{p.state === 'ready' ? 'The story is written.' : 'This is what was finished before it ended.'} Accepting it replaces the rooms, the people and the story of this game. The version you have now stays in the list of versions, and your own pictures stay too.</p>}
    {all.map((c) => <div key={c.n} className="ad-ai-change">
      <label className="gs-check"><input type="checkbox" checked={on.includes(c.n)} disabled={off} onChange={() => setOn(toggled(all, on, c.n))} /><strong>{c.do === 'add' ? 'New: ' : c.do === 'remove' ? 'Taken out: ' : ''}{c.title}</strong></label>
      {c.why && <p className="muted small">{c.why}</p>}
      <dl>{c.lines.map((l, i) => <div key={i}>{l.field && <dt>{l.field}</dt>}{l.from && <dd><del>{l.from}</del></dd>}{l.to && <dd><ins>{l.to}</ins></dd>}</div>)}</dl>
      {c.needs.length > 0 && <p className="muted small">Needs: {c.needs.map((n) => all.find((x) => x.n === n)?.title).join(', ')}</p>}
    </div>)}
    {problem && <p className="gs-warn" role="alert">{problem}</p>}
    {effect && !empty && <ul className="small" aria-label="What this does">
      {effect.verdict && <li>The story {VERDICT[effect.verdict.after]}.</li>}
      {effect.bytes && <li>Memory: {Math.round(effect.bytes.after / effect.bytes.most * 100)} %{effect.bytes.before !== null && ` (now ${Math.round(effect.bytes.before / effect.bytes.most * 100)} %)`}</li>}
      {effect.endings.map((e) => <li key={e.title}>Ending “{e.title}”: {e.change}</li>)}
      {effect.faults.map((f) => <li key={f.where} className="gs-warn">{f.message}. {f.fix}</li>)}
      {effect.warnings.map((w) => <li key={w} className="gs-warn">{w}</li>)}
    </ul>}
    {stale ? <p className="gs-warn">This was suggested for version {p.base}, and the game is version {version} now. <button type="button" className="btn btn-sm" disabled={off || p.state !== 'ready'} onClick={fit}>Fit it to version {version}</button></p>
      : <div className="row-actions">
        {play && <button type="button" className="btn" disabled={off || empty || !world || !!effect?.faults.length} onClick={() => play(world!, 1, null, '')}>Play it like this</button>}
        <button type="button" className="btn btn-primary" disabled={off || blocked || empty || !world || !!effect?.faults.length} onClick={() => take(whole ? null : on)}>{whole ? 'Use this story' : on.length === all.length ? 'Accept' : `Accept ${on.length} of ${all.length}`}</button>
      </div>}
    {blocked && !stale && <p className="muted small">Save your other changes first.</p>}
  </div>
}
