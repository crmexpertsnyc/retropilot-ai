import { useCallback, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { BuildFiles } from '../components/BuildFiles'
import { BuildWeb } from '../components/BuildWeb'
import { Card, Empty, Modal, Stat, formatBytes } from '../components/common'
import { useToast } from '../components/Toasts'
import { BROWSER_PLAY } from '../edition'
import { api, errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import { GAMES, onC64, pageOf } from '../services/webGame'
import type { World } from '../services/adventure'
import { PREVIEWS, still } from '../services/previews'
import { EXAMPLES, gameKind, listWith, question } from '../services/gameKinds'
import type { LaneLevel } from '../services/lanePlan'
import type { Level } from '../services/levelPlan'
import { HERO_MOVES, withMove } from '../services/platformPlan'
import type { PlatformLevel } from '../services/platformPlan'
import type { Board } from '../services/puzzlePlan'
import type { Maze } from '../services/mazePlan'
import type { Track } from '../services/trackPlan'
import type { Drawings } from '../services/sprites'
import type { Design, GameBuild, GameProject, Match, StudioOverview, TestKind } from '../services/gameStudio'
import { ShareWebGame } from './ShareWebGame'
import { GamePreview } from './GamePreview'
import { AdventureAi } from './AdventureAi'
import { AdventureEditor } from './AdventureEditor'
import { LaneEditor, LevelEditor } from './LevelEditor'
import { PlatformEditor } from './PlatformEditor'
import { PuzzleEditor } from './PuzzleEditor'
import { MazeEditor } from './MazeEditor'
import { TrackEditor } from './TrackEditor'
import { CoverPicker } from './CoverPicker'
import { SpriteEditor } from './SpriteEditor'
import { TunePicker } from './TunePicker'
import './platform.css'
import './gameStudio.css'

const TESTS: [TestKind, string][] = [['logic', 'Rules'], ['emulator-pal', 'VICE, PAL'], ['emulator-ntsc', 'VICE, NTSC']]
const CHOICES: [string, string, string[]][] = [
  ['difficulty', 'Difficulty', ['easy', 'normal', 'hard']], ['palette', 'Colors', ['ocean', 'ember', 'toxic', 'violet', 'ice']],
]
const TONE: Record<string, string> = {
  'emulator validated': 'supported', 'hardware validated': 'supported', 'human playtested': 'supported', failed: 'unsupported', 'not tested': 'unknown',
}
const when = (iso: string) => new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
const money = (usd: number) => `$${usd.toFixed(usd && usd < 0.1 ? 3 : 2)}`

/** What a job shows while it runs, and its error in words. One job at a time. */
function useJob() {
  const toast = useToast()
  const [busy, setBusy] = useState<string | null>(null)
  const run = async (label: string, job: () => Promise<unknown>) => {
    setBusy(label)
    try { await job() } catch (e) { toast(errorMessage(e), 'error') } finally { setBusy(null) }
  }
  return { busy, run }
}

export function GameStudioPage() {
  const [params, setParams] = useSearchParams()
  const [all, setAll] = useState<StudioOverview | { enabled: false } | null>(null)
  const [problem, setProblem] = useState('')
  const { busy, run } = useJob()
  const load = useCallback(() => gameStudio.overview().then((o) => { setAll(o); setProblem('') }, (e) => setProblem(errorMessage(e))), [])
  useEffect(() => { void load() }, [load])
  const id = params.get('game')

  if (!all) return <div className="page"><h1>Game Studio</h1>{problem ? <Empty>{problem}</Empty> : <p className="muted">Loading…</p>}</div>
  if (!all.enabled) {
    return (
      <div className="page">
        <h1>Game Studio</h1>
        <Card title="Make your own C64 games">
          <p>Describe a game in a sentence. The studio makes a design, builds a real program for the Commodore 64, tests it and packs it.</p>
          <p className="muted">It is new, so it starts switched off. It works without AI and without internet. It makes space shooters, platform games, puzzles, races, first-person shooters, point-and-click adventures, and lane games, where you serve customers at counters.</p>
          <button className="btn btn-primary" disabled={!!busy} onClick={() => run('on', async () => { await api.saveSettings({ GAME_STUDIO_ENABLED: true }); await load() })}>Switch on</button>
        </Card>
      </div>
    )
  }
  if (id) return <Game key={id} id={id} studio={all} back={() => { setParams({}); void load() }} />
  return <Overview all={all} reload={load} open={(game, ai) => setParams(ai ? { game, ai: '1' } : { game })} />
}

function Overview({ all, reload, open }: { all: StudioOverview; reload: () => Promise<void>; open: (id: string, ai?: boolean) => void }) {
  const [params, setParams] = useSearchParams()
  const wanted = params.get('studio') ?? ''
  const studio = all.studios.find((x) => x.id === wanted)
  const [text, setText] = useState('')
  const [ai, setAi] = useState(false)
  const [asked, setAsked] = useState<Match[] | null>(null)
  const [limit, setLimit] = useState(String(all.ai.limit))
  const { busy, run } = useJob()
  const n = all.numbers
  const name = (id: string) => all.studios.find((x) => x.id === id)?.name ?? id
  const engines = all.engines.filter((e) => !studio || e.studio === studio.id)
  const projects = all.projects.filter((p) => !studio || p.studio === studio.id)
  const examples = [...all.examples].reverse().filter((x) => !studio || x.studio === studio.id)
  const choose = (id: string) => { setAsked(null); setParams(id ? { studio: id } : {}) }
  const picker = useRef<HTMLDivElement>(null)
  /** ``other``: what to begin with while nothing is written yet. */
  const make = (choice: { studio?: string; engine?: string; sure?: boolean; blank?: boolean }, other = '') => run('new', async () => { const g = await gameStudio.create(choice.blank ? 'Two empty rooms' : text.trim().length < 3 && other ? other : text, ai && !choice.blank, choice); await reload(); open(g.id, !!g.proposal) })
  /** Words never change what a person chose. When both disagree, or words fit several studios, the person says which. */
  const begin = async () => {
    const found = (await gameStudio.match(text).catch(() => ({ matches: [] as Match[] }))).matches
    if (question(found, studio?.id ?? '')) return setAsked(found)
    await make(studio ? { studio: studio.id } : {})
  }
  return (
    <div className="page">
      <h1>Game Studio</h1>
      <div className="gs-studios" ref={picker} role="group" aria-label="Choose a studio">
        <button className={studio ? '' : 'on'} aria-pressed={!studio} onClick={() => choose('')}><strong>All studios</strong><span>Describe any game, and the studio finds the right place for it.</span></button>
        {all.studios.map((x) => <button key={x.id} data-studio={x.id} className={x === studio ? 'on' : ''} aria-pressed={x === studio} onClick={() => choose(x.id)}>
          <span className="gs-stills">{x.engines.filter((e) => PREVIEWS[e]).map((e) => <img key={e} src={still(e)} width={352} height={216} alt="" />)}</span>
          <strong>{x.name}</strong><span>{x.summary}</span></button>)}
      </div>
      {studio && <GamePreview key={studio.id} name={studio.name} engines={engines} busy={!!busy} close={() => { choose(''); picker.current?.querySelector<HTMLElement>(`[data-studio="${studio.id}"]`)?.focus() }}
        create={(engine) => void make({ engine, sure: true }, EXAMPLES[engine])} />}
      <Card title={studio ? `New game in ${studio.name}` : 'New game'}>
        <label className="field">What should the game be like?
          <textarea rows={text.length > 300 ? 12 : 4} maxLength={30000} value={text} placeholder={EXAMPLES[engines[0].id]} onChange={(e) => { setText(e.target.value); setAsked(null) }} />
        </label>
        <p className="muted small">A sentence is enough. You can also paste a whole description with headings. {studio ? `${studio.name} makes` : 'The studio makes'} {engines.map((e) => `${e.ask}s`).join(', ').replace(/, ([^,]*)$/, ' and $1')}, and tells you what it left out.</p>
        <AiChoice studio={all} ai={ai} setAi={setAi} />
        {asked && <div role="alert">
          <p>{studio ? `This sounds like something for ${asked[0].in}, not for ${studio.name}.` : 'This could become several kinds of games. Which one do you want?'}</p>
          <div className="row-actions">
            {asked.map((m) => <button key={m.engine} className="btn" disabled={!!busy} onClick={() => make({ engine: m.engine })}>{m.name} ({m.in})</button>)}
            {studio && engines.map((e) => <button key={e.id} className="btn btn-ghost" disabled={!!busy} onClick={() => make({ engine: e.id, sure: true })}>Make it a {e.ask} anyway</button>)}
          </div>
        </div>}
        <div className="row-actions">
          <button className="btn btn-primary" disabled={!!busy || text.trim().length < 3} onClick={() => void begin()}>{busy === 'new' ? 'Designing…' : 'Make a design'}</button>
          {!text && engines.filter((e) => EXAMPLES[e.id]).map((e) => <button key={e.id} className="btn btn-ghost" onClick={() => setText(EXAMPLES[e.id])}>Example text: {e.ask}</button>)}
          {!text && engines.filter((e) => e.editor === 'world').map((e) => <button key={e.id} className="btn" disabled={!!busy} onClick={() => make({ engine: e.id, blank: true })}>Begin with two empty rooms</button>)}
        </div>
      </Card>

      <Card title="Finished examples">
        <p className="muted small">Open one to play it, then change it as you like. What you change is your own copy.</p>
        <div className="row-actions">
          {examples.map((x) => <button key={x.id} className="btn" disabled={!!busy}
            onClick={() => run(x.id, async () => { const g = await gameStudio.example(x.id); await reload(); open(g.id) })}>{busy === x.id ? 'Building…' : `Open ${x.title}`}</button>)}
        </div>
      </Card>

      {(!studio || studio.id === 'platform') && <Card title="Browser games">
        <p className="muted small">These run in any browser on a computer or phone, not on a C64. Play one, or start your own from it: your names, your story, your levels.</p>
        {GAMES.map((x) => <div key={x.id}>
          <p><strong>{x.title}</strong> <span className="muted">{x.summary}</span></p>
          <div className="row-actions">
            <a className="btn btn-primary" href={pageOf(x.id)} target="_blank" rel="noreferrer">Play {x.title}</a>
            {x.c64 && <Link className="btn" to={onC64(x.id)}>Play it on my C64</Link>}
            <Link className="btn" to={`/game-studio/web/${x.id}`}>Make your own from it</Link>
          </div>
          <ShareWebGame title={x.title} file={x.id} page={async () => { const r = await fetch(pageOf(x.id)); if (!r.ok) throw new Error(); return r.text() }} />
        </div>)}
      </Card>}

      <Card title="Games">
        {projects.length === 0 && <Empty>{studio ? `No games in ${studio.name} yet.` : 'No games yet.'}</Empty>}
        {projects.length > 0 && <ul className="pane-list">
          {projects.map((p) => (
            <li key={p.id}>
              <button className="btn btn-ghost grow" onClick={() => open(p.id)}>{p.title}</button>
              <button className="btn btn-sm" disabled={!!busy} aria-label={`Copy ${p.title}`} onClick={() => run(p.id, async () => { const g = await gameStudio.copy(p.id); await reload(); open(g.id) })}>Copy</button>
              <button className="btn btn-sm" disabled={!!busy} title="Keeps rules, levels and pictures; takes out names, texts and the logo" aria-label={`Use ${p.title} as a template`} onClick={() => run(p.id, async () => { const g = await gameStudio.copy(p.id, true); await reload(); open(g.id) })}>Use as template</button>
              {!studio && <span className="muted small">{name(p.studio)}</span>}
              <span className="badge badge-unknown">{p.stage}</span>
              <span className="muted small">{when(p.updatedAt)}</span>
            </li>
          ))}
        </ul>}
      </Card>

      <Card title="So far">
        <div className="gs-stats">
          <Stat label="Builds" value={n.builds} hint={n.buildsFailed ? `${n.buildsFailed} failed` : undefined} />
          <Stat label="Passed in VICE" value={n.emulator} />
          <Stat label="Ran on a real C64" value={n.hardware} />
          <Stat label="Playtests" value={n.playtests} />
          <Stat label="Approved" value={n.approved} />
          <Stat label="AI costs" value={money(n.usd)} hint="Estimate" />
        </div>
      </Card>

      <Card title="Agents" actions={
        <button className={`btn btn-sm ${all.stopped ? 'btn-primary' : 'btn-danger'}`} disabled={!!busy}
          onClick={() => run('stop', async () => { await gameStudio.control({ stopped: !all.stopped }); await reload() })}>{all.stopped ? 'Let agents work' : 'Stop all agents'}</button>}>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Agent</th><th>State</th><th>Limits</th><th>A person approves</th><th /></tr></thead>
            <tbody>
              {all.agents.map((a) => (
                <tr key={a.id}>
                  <td><strong>{a.name}</strong><div className="muted small">{a.does}</div></td>
                  <td><span className={`badge badge-${a.health === 'ready' ? 'supported' : a.health === 'failing' ? 'unsupported' : 'unknown'}`}>{a.health}</span></td>
                  <td className="small">{a.ready && <>{a.seconds} s, {a.tries === 1 ? '1 try' : `${a.tries} tries`}{a.usd > 0 && `, ${money(a.usd)}`}</>}</td>
                  <td className="small">{a.approval}</td>
                  <td>{a.ready && <button className="btn btn-sm" disabled={!!busy} aria-label={`${a.on ? 'Switch off' : 'Switch on'}: ${a.name}`}
                    onClick={() => run(a.id, async () => { await gameStudio.control({ agent: a.id, on: !a.on }); await reload() })}>{a.on ? 'Switch off' : 'Switch on'}</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title="Settings">
        <label className="gs-check"><input type="checkbox" checked={all.ai.cloudAllowed} disabled={!!busy}
          onChange={(e) => { const on = e.target.checked; void run('ai', async () => { await api.saveSettings({ GAME_STUDIO_CLOUD_AI: on }); await reload() }) }} />
          Let the studio send my wishes and designs to an AI on the internet</label>
        <div className="gs-form">
          <label className="field">Most AI money for one game, in dollars
            <input type="number" min={0} max={1000} step={0.5} value={limit} onChange={(e) => setLimit(e.target.value)} /></label>
        </div>
        <div className="row-actions">
          <button className="btn" disabled={!!busy || limit === '' || Number(limit) === all.ai.limit}
            onClick={() => run('limit', async () => { await api.saveSettings({ GAME_STUDIO_USD_LIMIT: Number(limit) }); await reload() })}>Save limit</button>
          <button className="btn btn-ghost" disabled={!!busy} onClick={() => run('off', async () => { await api.saveSettings({ GAME_STUDIO_ENABLED: false }); await reload() })}>Switch the Game Studio off</button>
        </div>
        {all.engines.map((e) => (
          <details key={e.id}><summary>{e.name} engine {e.version}</summary>
            <p>{e.summary}</p><ul>{e.limitations.map((l) => <li key={l}>{l}</li>)}</ul></details>
        ))}
      </Card>
    </div>
  )
}

function AiChoice({ studio, ai, setAi }: { studio: StudioOverview; ai: boolean; setAi: (on: boolean) => void }) {
  if (!studio.ai.usable) return null
  return <label className="gs-check"><input type="checkbox" checked={ai} onChange={(e) => setAi(e.target.checked)} />
    {studio.ai.local ? 'Use my own AI model' : 'Use AI. The text is sent to the internet and costs a little.'}</label>
}

function Game({ id, studio, back }: { id: string; studio: StudioOverview; back: () => void }) {
  const [g, setG] = useState<GameProject | null>(null)
  const [problem, setProblem] = useState('')
  const [wish, setWish] = useState('')
  const [ai, setAi] = useState(false)
  const [white, setWhite] = useState(false)
  const [form, setForm] = useState<Design | null>(null)
  const [drawn, setDrawn] = useState<number | null>(null)
  const [art, setArt] = useState<{ version: number; data: Drawings } | null>(null)
  const [artOpen, setArtOpen] = useState(false)
  const [levelsOpen, setLevelsOpen] = useState(false)
  const [painted, setPainted] = useState<number | null>(null)
  const [trial, setTrial] = useState<{ level: number; src: string; title?: string; note?: string } | null>(null)
  const { busy, run } = useJob()
  const [params] = useSearchParams(), aiFirst = params.get('ai') === '1'
  const version = g?.version
  const needArt = artOpen || levelsOpen && ['blocks', 'world', 'board', 'track', 'maze'].includes(g?.engine.editor ?? '')
  useEffect(() => { if (needArt && version) gameStudio.drawings(id).then((data) => setArt({ version, data }), (e) => setProblem(errorMessage(e))) }, [needArt, id, version])
  const reload = useCallback(() => gameStudio.game(id).then(setG, (e) => setProblem(errorMessage(e))), [id])
  useEffect(() => { void reload() }, [reload])
  /** Runs a job and shows the game it gives back. After an error the page is read again: a failed run is written down too. */
  const act = (label: string, job: () => Promise<GameProject>) => run(label, async () => { try { setG(await job()) } catch (e) { void reload(); throw e } })

  if (!g) return <div className="page"><button className="btn btn-ghost gs-back" onClick={back}>← All games</button>{problem ? <Empty>{problem}</Empty> : <p className="muted">Loading…</p>}</div>
  const s = form ?? g.spec
  const kind = gameKind(g.spec.genre)
  const { editor, actions } = g.engine, lanes = editor === 'lanes'
  const showLevel = (level: number, plan: unknown[]) => run('try', async () => { const r = await gameStudio.tryLevel(id, level, plan); setTrial({ level, src: `/emulator/play.html?try=${id}&v=${r.sha256}&port=${r.joystickPort}`, ...(editor === 'board' && { title: `Board ${level}`, note: 'Fire starts the board. Arrow keys, a gamepad or touch move. While you play, fire (Space) takes a move back; Run/Stop pauses.' }), ...(editor === 'track' && { title: `Track ${level}`, note: 'Fire starts the race. Push up or hold fire (Space) to speed up, down to brake, left and right to steer. Run/Stop pauses.' }), ...(editor === 'maze' && { title: `Maze ${level}`, note: 'Fire starts the maze. Up and down walk, left and right turn, fire (Space) shoots. Run/Stop pauses and shows the map.' }) }) })
  const playWorld = (world: World, level: number, given: Record<string, number> | null, name: string) => void run('try', async () => {
    const r = await gameStudio.tryWorld(id, world, level, given ?? undefined)
    const test = given && Object.keys(given).length > 0
    setTrial({ level, src: `/emulator/play.html?try=${id}&v=${r.sha256}&port=${r.joystickPort}`, title: name ? `${test ? 'Test in' : 'Room'}: ${name}` : 'The whole game',
      note: `Fire begins. The joystick or the arrow keys move the pointer, and fire or Space chooses.${test ? ' This is a test with changed values, not a real play through.' : name ? ' It begins in this room.' : ''} Nothing here is saved.` })
  })
  const own = Array.isArray(g.spec.plan) && g.spec.plan.length > 0
  const drawing = drawn === g.version || painted === g.version
  const levelProps = <L,>() => ({
    plan: g.plan as L[], version: g.version, own, busy: !!busy, onDirty: setDrawn, tryLevel: BROWSER_PLAY ? (level: number, plan: L[]) => void showLevel(level, plan) : undefined,
    save: (plan: L[]) => new Promise<void>((done, failed) => { void act('levels', async () => { try { const r = await gameStudio.saveLevels(id, plan); setForm(null); done(); return r } catch (e) { failed(e); throw e } }) }),
  })
  const stage = studio.stages.indexOf(g.stage)
  const approved = g.approved === g.version
  const build = g.builds[0]
  return (
    <div className="page">
      <button className="btn btn-ghost gs-back" onClick={back}>← All games</button>
      <h1>{String(g.spec.title)}</h1>
      <ol className="gs-stages" aria-label="Where this game is">
        {studio.stages.map((name, i) => <li key={name} className={i < stage ? 'done' : i === stage ? 'now' : ''} aria-current={i === stage ? 'step' : undefined}>{name}</li>)}
      </ol>

      <Card title={`Design, version ${g.version}`} actions={approved ? <span className="badge badge-supported">Approved</span> : undefined}>
        {g.notes.map((n) => <p key={n} className="muted">{n}</p>)}
        <form onSubmit={(e) => { e.preventDefault(); void act('wish', async () => { const r = await gameStudio.change(id, wish, ai); if (r.understood) { setWish(''); setForm(null) } return r }) }}>
          <label className="field">What should change?
            <input value={wish} maxLength={1000} placeholder={kind.wish} onChange={(e) => setWish(e.target.value)} /></label>
          {editor !== 'world' && <AiChoice studio={studio} ai={ai} setAi={setAi} />}
          <div className="row-actions"><button className="btn" disabled={!!busy || wish.trim().length < 3}>{busy === 'wish' ? 'Changing…' : 'Change'}</button></div>
        </form>
        {g.understood !== undefined && <div role="status">
          {g.understood ? <ul>{g.answer?.map((a) => <li key={a}>{a}</li>)}</ul>
            : <p>Nothing was changed: the studio did not understand that. Try {kind.hint}, or change the fields below.</p>}</div>}
        <details>
          <summary>All fields</summary>
          <div className="gs-form">
            {kind.texts.map(([k, label, max]) => (
              <label key={k} className="field">{label}<input value={String(s[k])} maxLength={max} onChange={(e) => setForm({ ...s, [k]: e.target.value })} /></label>))}
            {kind.lists.flatMap(([k, label, count, max]) => Array.from({ length: count }, (_, i) => (
              <label key={`${k}${i}`} className="field">{label(i)}<input value={(s[k] as string[])[i] ?? ''} maxLength={max} onChange={(e) => setForm({ ...s, [k]: listWith(s[k] as string[], i, e.target.value) })} /></label>)))}
            {Array.isArray(s.moves) && s.scroll === true && Array.from({ length: Math.max(1, (s.heroes as string[]).length) }, (_, i) => (
              <label key={`move${i}`} className="field">{(s.heroes as string[])[i] ? `${(s.heroes as string[])[i]}: special move` : 'Special move (down and fire)'}
                <select value={(s.moves as string[])[i] ?? 'none'} onChange={(e) => setForm({ ...s, moves: withMove(s.moves as string[], i, e.target.value) })}>
                  {HERO_MOVES.map(([k, name]) => <option key={k} value={k}>{name}</option>)}</select></label>))}
            {kind.numbers.map(([k, label, min, max]) => (
              <label key={k} className="field">{own && k === 'enemies_per_level' ? 'Enemies (changes all waves)' : own && k === 'customers_per_level' ? 'People (changes all levels)' : own && k === 'screens_per_level' ? 'Screens in a level (new ones only)' : label}<input type="number" min={min} max={max} value={String(s[k])} onChange={(e) => setForm({ ...s, [k]: e.target.value === '' ? '' : Number(e.target.value) })} /></label>))}
            {CHOICES.filter(([k]) => k in s).map(([k, label, options]) => (
              <label key={k} className="field">{label}<select value={String(s[k])} onChange={(e) => setForm({ ...s, [k]: e.target.value })}>{options.map((o) => <option key={o}>{o}</option>)}</select></label>))}
            <label className="field">Joystick port<select value={String(s.joystick_port)} onChange={(e) => setForm({ ...s, joystick_port: Number(e.target.value) })}><option>1</option><option>2</option></select></label>
          </div>
          {([['music', 'Music'], ['sound_effects', 'Sound effects'], ['extra_life', kind.extraLife], ['fuel', 'The car needs fuel'], ['sidestep', 'Steps to the side (joystick down with left or right)'], ['scroll', 'Levels scroll with the player'], ['throwing', 'The player can throw things (joystick down)'], ...(lanes ? [] : [['two_players', 'Two players can take turns']] as const), ...(lanes ? [['boosts', 'Power-ups to catch'], ['hazards', 'Things that go wrong'], ['bonus', 'Bonus rounds between levels'], ['boss', 'A boss in the last level'], ['more_guests', 'Five more kinds of people'], ['more_hazards', 'Four more things that go wrong'], ['endless', 'Endless play after the last level'], ['two_players', 'Two players can take turns'], ['demo', 'The game plays by itself between the title pages']] as const : [])] as const).filter(([k]) => k in s).map(([k, label]) => (
            <label key={k} className="gs-check"><input type="checkbox" checked={!!s[k]} onChange={(e) => setForm({ ...s, [k]: e.target.checked })} />{label}</label>))}
          <div className="row-actions">
            <button className="btn" disabled={!!busy || !form} onClick={() => act('edit', async () => { const r = await gameStudio.edit(id, Object.fromEntries(Object.entries(form!).filter(([k, v]) => v !== g.spec[k]))); setForm(null); return r })}>Save fields</button>
            {form && <button className="btn btn-ghost" onClick={() => setForm(null)}>Undo</button>}
          </div>
        </details>
        {actions.includes('logo') && <details>
          <summary>Your logo</summary>
          {g.spec.logo && <img className="gs-logo" src={gameStudio.logo(id, g.version)} alt="The logo as the C64 shows it" />}
          <p className="muted small">It is shown before the title. The C64 has 16 colors, one for each block of 8 by 8 dots, so simple logos look best. Use a logo you may use.</p>
          <label className="field">On a background that is
            <select value={white ? 'white' : 'black'} onChange={(e) => setWhite(e.target.value === 'white')}><option>black</option><option>white</option></select></label>
          <div className="row-actions">
            <label className="btn gs-file">{busy === 'logo' ? 'Working…' : g.spec.logo ? 'Choose another picture' : 'Choose a picture'}
              <input type="file" accept="image/png,image/jpeg,image/gif,image/webp,image/bmp" disabled={!!busy || !!form || drawing}
                onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ''; if (file) void act('logo', () => gameStudio.setLogo(id, file, white)) }} /></label>
            {g.spec.logo && <button className="btn btn-ghost" disabled={!!busy || !!form || drawing} onClick={() => act('nologo', () => gameStudio.edit(id, { logo: '' }))}>Take the logo out</button>}
          </div>
          {(form || drawing) && <p className="muted small">Save your other changes first.</p>}
        </details>}
        {actions.includes('pictures') && <details onToggle={(e) => setArtOpen(e.currentTarget.open)}>
          <summary>Pictures and colors</summary>
          <p className="muted small">Draw the people and things of your game yourself, and choose their colors. Draw only what is yours or may be used.</p>
          {art && <SpriteEditor key={art.version} from={art.data} busy={!!busy || !!form || drawn === g.version} onDirty={(dirty) => setPainted(dirty ? g.version : null)}
            save={(sprites, colors) => act('pictures', async () => { const r = await gameStudio.edit(id, { sprites, colors: { ...(g.spec.colors as Record<string, number>), ...colors } }); setPainted(null); return r })} />}
          {Object.keys(g.spec.colors ?? {}).length > 0 && <button className="btn btn-ghost" disabled={!!busy || !!form || drawing} onClick={() => act('colors', () => gameStudio.edit(id, { colors: {} }))}>Use the colors of the palette again</button>}
          {(form || drawn === g.version) && <p className="muted small">Save your other changes first.</p>}
        </details>}
        <details>
          <summary>Music</summary>
          <TunePicker mood={String(g.spec.mood)} seed={Number(g.spec.music_seed)} busy={!!busy || !!form || drawing}
            choose={(mood, seed) => act('tune', () => gameStudio.edit(id, { mood, music_seed: seed, music: true }))} />
          {(form || drawing) && <p className="muted small">Save your other changes first.</p>}
        </details>
        {g.problems.length > 0 && <div role="alert"><p>{editor === 'world' ? 'This game can’t be built yet:' : 'This game can\'t be finished yet. Change the drawing of these ' + kind.levels.toLowerCase() + ':'}</p><ul>{g.problems.map((p) => <li key={p}>{p}</li>)}</ul></div>}
        {editor === 'world' && <details open={aiFirst || undefined}>
          <summary>Write with AI</summary>
          <AdventureAi id={id} version={g.version} ai={studio.ai} blocked={!!form || drawing} busy={!!busy} play={BROWSER_PLAY ? playWorld : undefined}
            accept={(proposal, changes) => new Promise<void>((done, failed) => { void act('ai', async () => { try { const r = await gameStudio.accept(id, proposal, changes); done(); return r } catch (e) { failed(e); throw e } }) })} />
        </details>}
        <details onToggle={(e) => setLevelsOpen(e.currentTarget.open)}>
          <summary>{kind.levels}</summary>
          {editor === 'world' ? art?.data.kit ? <AdventureEditor id={id} world={g.spec.world as World} version={g.version} art={art.data} busy={!!busy || !!form} onDirty={setDrawn} play={BROWSER_PLAY ? playWorld : undefined}
            save={(world, base) => new Promise<number>((done, failed) => { void act('levels', async () => { try { const r = await gameStudio.saveWorld(id, world, base); done(r.version); return r } catch (e) { failed(e); throw e } }) })} /> : <p className="muted">Loading…</p> : editor === 'blocks' ? <PlatformEditor {...levelProps<PlatformLevel>()} art={art?.version === g.version ? art.data : null} theme={String(g.spec.theme)} scroll={!!g.spec.scroll} />
            : editor === 'board' ? <PuzzleEditor {...levelProps<Board>()} art={art?.version === g.version ? art.data : null} look={String(g.spec.look)} />
            : editor === 'maze' ? <MazeEditor {...levelProps<Maze>()} art={art?.version === g.version ? art.data : null} look={String(g.spec.look)} />
            : editor === 'track' ? <TrackEditor {...levelProps<Track>()} art={art?.version === g.version ? art.data : null} look={String(g.spec.look)} />
            : lanes ? <LaneEditor {...levelProps<LaneLevel>()} guests={[...g.spec.guest_names as string[], ...(g.spec.extra_names as string[] | undefined ?? [])]} hazards={[...g.spec.hazard_names as string[], ...(g.spec.extra_hazards as string[] | undefined ?? [])]} /> : <LevelEditor {...levelProps<Level>()} />}
        </details>
        <details>
          <summary>Versions</summary>
          <ul className="pane-list">
            {g.versions.map((v) => (
              <li key={v.n}><span className="gs-grow"><strong>{v.n}</strong> {v.why}{v.changes.length > 0 && <span className="muted small"> · {v.changes.join(', ')}</span>}</span>
                {v.n !== g.version && <button className="btn btn-sm" disabled={!!busy} onClick={() => act('revert', async () => { const r = await gameStudio.revert(id, v.n); setForm(null); return r })}>Go back to this</button>}</li>
            ))}
          </ul>
        </details>
        <div className="row-actions">
          {!approved && <button className="btn btn-primary" disabled={!!busy || !!form || drawing} onClick={() => act('ok', () => gameStudio.approveDesign(id, g.version))}>Approve design</button>}
          {approved && <button className={`btn ${build?.version === g.version ? '' : 'btn-primary'}`} disabled={!!busy || !!form || drawing} onClick={() => act('build', () => gameStudio.build(id))}>{busy === 'build' ? 'Building…' : build?.version === g.version ? 'Build again' : 'Build'}</button>}
        </div>
      </Card>

      <CoverPicker id={id} version={g.version} tested={build ? `${build.id}${build.tests['emulator-pal']?.at ?? ''}` : ''} busy={!!busy} />

      {trial && <Trial {...trial} close={() => setTrial(null)} />}

      {build && <BuildCard key={build.id} g={g} b={build} studio={studio} busy={busy} act={act} run={run} />}

      {g.builds.length > 1 && <Card title="Older builds">
        <ul className="pane-list">{g.builds.slice(1).map((b) => (
          <li key={b.id}><span className="gs-grow">Design {b.version}, {when(b.at)}</span>{b.approved && <span className="badge badge-supported">Approved</span>}
            {b.ok ? <a className="btn btn-sm" href={gameStudio.file(id, b.id, 'game.prg')} download>PRG</a> : <span className="badge badge-unsupported">Failed</span>}</li>))}</ul>
      </Card>}

      <Card title="Work done" actions={<span className="muted small">AI costs {money(g.usd)} of {money(g.limit)}</span>}>
        <ul className="pane-list gs-short">{g.runs.map((r, i) => (
          <li key={i}><span className="gs-grow">{studio.agents.find((a) => a.id === r.agent)?.name ?? r.agent}{r.why && <span className="muted small"> · {r.why}</span>}</span>
            <span className="muted small">{r.seconds} s</span><span className={`badge badge-${r.state === 'done' ? 'supported' : 'unsupported'}`}>{r.state}</span></li>))}</ul>
      </Card>
    </div>
  )
}

/** One level in the browser. Closing it ends the game; nothing is kept. */
function Trial({ level, src, title = `Level ${level}`, note, close }: { level: number; src: string; title?: string; note?: string; close: () => void }) {
  const frame = useRef<HTMLIFrameElement>(null)
  useEffect(() => {
    const heard = (e: MessageEvent) => { if (e.origin === window.location.origin && e.source === frame.current?.contentWindow && e.data?.type === 'c64-exit') close() }
    window.addEventListener('message', heard)
    return () => window.removeEventListener('message', heard)
  })
  return (
    <Modal open title={title} onClose={close}>
      <iframe ref={frame} className="gs-trial" src={src} title={`${title} in the emulator`} allow="autoplay; fullscreen; gamepad" allowFullScreen
        onLoad={() => window.setTimeout(() => frame.current?.focus(), 300)} />
      <p className="muted small">{note ?? 'Fire starts the game. Arrow keys and Space, a gamepad or touch. After GAME OVER it begins at this level again.'}</p>
    </Modal>
  )
}

function BuildCard({ g, b, studio, busy, act, run }: {
  g: GameProject; b: GameBuild; studio: StudioOverview; busy: string | null
  act: (label: string, job: () => Promise<GameProject>) => Promise<void>; run: (label: string, job: () => Promise<unknown>) => Promise<void>
}) {
  const navigate = useNavigate()
  const [ask, setAsk] = useState(false)
  const [play, setPlay] = useState({ verdict: '', target: 'vice-pal', serious: false, minutes: 10, notes: '' })
  const [version, setVersion] = useState('1.0.0')
  if (!b.ok) {
    return <Card title="The build failed">{b.problems.map((p, i) => (
      <div key={i}><strong>{p.row > 0 && `Row ${p.row}: `}{p.message}</strong>{p.text && <pre className="code-sample">{p.text}</pre>}{p.hint && <p className="muted">{p.hint}</p>}</div>))}</Card>
  }
  const title = String(g.spec.title)
  const shots = (['emulator-pal', 'emulator-ntsc'] as const).flatMap((k) => (b.tests[k]?.screenshots ?? []).map((f) => `${k}/${f}`))
  const nameOpen = b.gates.some((x) => x.id === 'name' && !x.ok)
  const open = b.gates.filter((x) => !x.ok && x.id !== 'approval')
  const step = (heading: string, body: ReactNode) => <section className="gs-step"><h3>{heading}</h3>{body}</section>
  return (
    <Card title={`Build of version ${b.version}`} actions={<span className="muted small">{formatBytes(b.bytes ?? 0)} · {when(b.at)}</span>}>
      {b.version !== g.version && <p>The design has changed since this build.</p>}
      {step('Play', <>
        <div className="row-actions">
          {BROWSER_PLAY && <button className="btn btn-primary" disabled={!!busy} onClick={() => run('play', async () => navigate(`/emulate/${b.gameId ?? (await gameStudio.library(g.id, b.id)).builds.find((x) => x.id === b.id)!.gameId}`))}>Play in the browser</button>}
          {!BROWSER_PLAY && <button className="btn" disabled={!!busy || !!b.gameId} onClick={() => act('library', () => gameStudio.library(g.id, b.id))}>{b.gameId ? 'In the library' : 'Add to the library'}</button>}
          <button className="btn" disabled={!!busy || !studio.device.connected} title={studio.device.connected ? undefined : 'The C64 is not connected'} onClick={() => setAsk(true)}>{busy === 'c64' ? 'Starting…' : studio.device.simulated ? 'Start on the simulated C64' : 'Start on my C64'}</button>
          <a className="btn" href={gameStudio.file(g.id, b.id, 'game.prg')} download>PRG</a>
          {Array.isArray(g.spec.formats) && g.spec.formats.includes('d64') && <a className="btn" href={gameStudio.file(g.id, b.id, 'game.d64')} download>D64</a>}
          <button className="btn btn-ghost" disabled={!!busy} onClick={() => run('editor', async () => { await gameStudio.editor(g.id, b.id); navigate('/studio') })}>Copy the source to Byte School</button>
        </div>
        {g.engine.tip && <p className="muted small">{g.engine.tip}</p>}
        <BuildFiles game={g.id} build={b.id} title={title} />
        <BuildWeb game={g.id} build={b.id} title={title} approved={!!b.approved} />
        {b.hardware.length > 0 && <p role="status">{(() => {
          const h = b.hardware[b.hardware.length - 1]
          return h.simulated ? 'Started on the simulated C64. That proves nothing about a real one.'
            : h.verified ? `It runs on ${h.product || 'the C64'}, firmware ${h.firmware || 'unknown'}.` : `It was not seen running on the C64. ${h.why}`
        })()}</p>}
      </>)}

      {step('Tests', <>
        <div className="row-actions">
          {TESTS.map(([kind, label]) => <button key={kind} className="btn" disabled={!!busy || (kind !== 'logic' && !studio.emulator.ok)} onClick={() => act(kind, () => gameStudio.test(g.id, b.id, kind))}>{busy === kind ? 'Testing…' : label}</button>)}
        </div>
        {!studio.emulator.ok && <p className="muted">The VICE tests can't run here. {studio.emulator.why}</p>}
        {TESTS.map(([kind, label]) => { const t = b.tests[kind]; return t && (
          <details key={kind} open={!t.ok}><summary>{label}: {t.ok ? 'passed' : 'failed'} <span className="muted small">{when(t.at)}</span></summary>
            <ul className="gs-gates">{t.checks.map((c) => <li key={c.id} className={c.ok ? 'ok' : 'open'}>{c.label}<span className="muted small"> {c.seen}</span></li>)}</ul></details>) })}
        {shots.length > 0 && <div className="gs-shots">{shots.map((f) => <img key={f} loading="lazy" src={gameStudio.file(g.id, b.id, f)} alt={`Picture from the test: ${f.split('/')[1].replace('.png', '')}`} />)}</div>}
        <table><thead><tr><th>Target</th><th>State</th></tr></thead><tbody>{b.compatibility.map((c) => <tr key={c.id}><td>{c.name}</td><td><span className={`badge badge-${TONE[c.state] ?? 'unknown'}`}>{c.state}</span></td></tr>)}</tbody></table>
      </>)}

      {step('Your playtest', <>
        {b.playtests.map((p, i) => <p key={i}>{p.verdict === 'good' ? 'Good' : 'Not good'}{p.serious && ', with a serious defect'}, {p.minutes} minutes. {p.notes}</p>)}
        <div className="gs-form">
          <label className="field">Played on<select value={play.target} onChange={(e) => setPlay({ ...play, target: e.target.value })}>{b.compatibility.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
          <label className="field">How was it?<select value={play.verdict} onChange={(e) => setPlay({ ...play, verdict: e.target.value, serious: e.target.value === 'bad' && play.serious })}><option value="">Choose…</option><option value="good">Good</option><option value="bad">Not good yet</option></select></label>
          <label className="field">Minutes<input type="number" min={0} max={600} value={play.minutes} onChange={(e) => setPlay({ ...play, minutes: Number(e.target.value) })} /></label>
          <label className="field field-wide">Notes<textarea rows={2} maxLength={2000} value={play.notes} onChange={(e) => setPlay({ ...play, notes: e.target.value })} /></label>
        </div>
        {play.verdict === 'bad' && <label className="gs-check"><input type="checkbox" checked={play.serious} onChange={(e) => setPlay({ ...play, serious: e.target.checked })} />It has a serious defect. This build can't be released.</label>}
        <div className="row-actions"><button className="btn" disabled={!!busy || !play.verdict} onClick={() => act('playtest', async () => { const r = await gameStudio.playtest(g.id, b.id, play); setPlay({ ...play, verdict: '', serious: false, notes: '' }); return r })}>Save playtest</button></div>
      </>)}

      {step('Release', <>
        <ul className="gs-gates">{b.gates.map((x) => <li key={x.id} className={x.ok ? 'ok' : 'open'}>{x.label}</li>)}</ul>
        <div className="row-actions">
          {nameOpen && b.version === g.version && <button className="btn" disabled={!!busy} onClick={() => act('name', () => gameStudio.nameChecked(g.id, title))}>I checked the name “{title}”</button>}
          {!b.approved && <button className="btn" disabled={!!busy || open.length > 0} onClick={() => act('approve', () => gameStudio.approve(g.id, b.id))}>Approve release</button>}
        </div>
        <div className="gs-form"><label className="field">Version<input value={version} maxLength={11} onChange={(e) => setVersion(e.target.value)} /></label></div>
        <div className="row-actions">
          <button className="btn" disabled={!!busy} onClick={() => act('pack', () => gameStudio.pack(g.id, b.id, version, true))}>{busy === 'pack' ? 'Packing…' : b.approved ? 'Make the package' : 'Make a draft package'}</button>
        </div>
        {b.packages.map((p) => <p key={p.file}><a href={gameStudio.file(g.id, b.id, p.file)} download>{p.file}</a> <span className="muted small">{formatBytes(p.bytes)}</span></p>)}
        <p className="muted small">Nothing is uploaded. The package holds a text for the itch.io page and the steps to publish it yourself.</p>
      </>)}

      <Modal open={ask} title={`Start ${title} on the C64?`} onClose={() => setAsk(false)} footer={<>
        <button className="btn" onClick={() => setAsk(false)}>Cancel</button>
        <button className="btn btn-primary" onClick={() => { setAsk(false); void act('c64', () => gameStudio.hardware(g.id, b.id)) }}>Start</button></>}>
        <p>The C64 is reset, and what runs there now is stopped. Unsaved progress is lost.</p>
      </Modal>
    </Card>
  )
}
