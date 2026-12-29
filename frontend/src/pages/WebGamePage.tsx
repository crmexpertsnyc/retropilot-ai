import { useEffect, useMemo, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Card, Empty } from '../components/common'
import { useToast } from '../components/Toasts'
import { errorMessage } from '../services/api'
import { line } from '../services/sprites'
import { BANNERS, BANNER_WIDE, GAMES, HEROES, HIGH, TEXTS, THEMES, TOOLS, WIDE, checkLevel, damage, dressed, moreHeroes, neutral, pageOf, paint, readGame, writeGame } from '../services/webGame'
import type { WebGame, WebLevel } from '../services/webGame'
import { HeroPainter } from './HeroPainter'
import { ShareWebGame } from './ShareWebGame'
import './platform.css'
import './gameStudio.css'

const LOOK: Record<string, [string, string?]> = {
  '#': ['#56ac4d'], B: ['#b2b2b2'], '=': ['#75cec8'], C: ['#7b7b7b', '#fff'], D: ['#edf171', '#553800'], '>': ['#4a4a4a', '#edf171'], '<': ['#4a4a4a', '#edf171'], X: ['#813338', '#edf171'],
  '^': ['', '#ffffff'], e: ['', '#ff7a7a'], P: ['#2e2c9b', '#fff'], E: ['#2e2c9b', '#a9ff9f'], K: ['#2e2c9b', '#75cec8'], W: ['#553800', '#fff'],
}
const SHOWN: Record<string, string> = { P: 'GO', E: 'EXIT', K: 'SAVE', W: 'SIGN', $: '$$', 1: 'A', 2: 'B', 3: '?', 4: '↩', A: 'BOSS', Y: 'SW' }
const colors = (c: string) => LOOK[c] ?? ['', 'mtpgzZ'.includes(c) ? '#ff9d8a' : 'RO'.includes(c) ? '#75cec8' : '#edf171']

function Map({ level, screen, letter, put }: { level: WebLevel; screen: number; letter: string; put: (dots: [number, number][]) => void }) {
  const ref = useRef<HTMLCanvasElement>(null), last = useRef<[number, number] | null>(null)
  const [at, setAt] = useState<[number, number]>([0, 0])
  const rows = [...level.parts, ...level.rooms][screen]
  useEffect(() => {
    const pen = ref.current?.getContext('2d')
    if (!pen) return
    pen.fillStyle = level.theme === 'fields' ? '#33318c' : level.theme === 'dusk' ? '#5b2563' : '#15151c'
    pen.fillRect(0, 0, WIDE * 32, HIGH * 32)
    pen.textAlign = 'center'; pen.textBaseline = 'middle'
    rows.forEach((r, y) => [...r].forEach((c, x) => {
      pen.strokeStyle = 'rgba(255,255,255,.1)'; pen.strokeRect(x * 32 + .5, y * 32 + .5, 32, 32)
      if (c === '.') return
      const [fill, ink = '#000'] = colors(c)
      if (fill) { pen.fillStyle = fill; pen.fillRect(x * 32 + 1, y * 32 + 1, 30, c === '=' ? 12 : 30) }
      if (c === '#' || c === 'B' || c === '=') return
      const s = SHOWN[c] ?? c
      pen.fillStyle = ink; pen.font = `bold ${s.length > 2 ? 11 : 20}px monospace`; pen.fillText(s, x * 32 + 16, y * 32 + 17)
    }))
    pen.strokeStyle = '#fff'; pen.strokeRect(at[0] * 32 + 1, at[1] * 32 + 1, 30, 30)
  }, [rows, level.theme, at])
  const where = (e: PointerEvent<HTMLCanvasElement>): [number, number] => { const b = e.currentTarget.getBoundingClientRect(); return [Math.max(0, Math.min(WIDE - 1, Math.floor((e.clientX - b.left) / b.width * WIDE))), Math.max(0, Math.min(HIGH - 1, Math.floor((e.clientY - b.top) / b.height * HIGH)))] }
  const key = (e: KeyboardEvent) => {
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]
    if (d) { e.preventDefault(); setAt(([x, y]) => [Math.max(0, Math.min(WIDE - 1, x + d[0])), Math.max(0, Math.min(HIGH - 1, y + d[1]))]) } else if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); put([at]) }
  }
  return <canvas ref={ref} width={WIDE * 32} height={HIGH * 32} className="gs-room" tabIndex={0} role="application" onKeyDown={key}
    aria-label={`Screen ${screen + 1}. Column ${at[0] + 1}, row ${at[1] + 1}: ${TOOLS.find(([l]) => l === rows[at[1]][at[0]])?.[1]}. Arrow keys move, space draws ${TOOLS.find(([l]) => l === letter)?.[1]}.`}
    onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); const p = where(e); last.current = p; setAt(p); put([p]) }}
    onPointerMove={(e) => { if (!last.current) return; const p = where(e); if (p.join() === last.current.join()) return; put(line(last.current[0], last.current[1], p[0], p[1]) as [number, number][]); last.current = p; setAt(p) }}
    onPointerUp={() => { last.current = null }} onPointerCancel={() => { last.current = null }} />
}

const save = (name: string, text: string, type: string) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000) }
const Text = ({ label, value, max, set }: { label: string; value: string; max: number; set: (v: string) => void }) => <label className="field">{label}<input value={value} maxLength={max} onChange={(e) => set(e.target.value)} /></label>
/** What the player learns after a level, and the question that opens the next one. */
function Lesson({ level, set }: { level: WebLevel; set: (level: WebLevel) => void }) {
  const q = level.quiz
  return <details><summary>What this level teaches{level.lesson ? `: ${level.lesson[0]}` : ''}</summary>
    {level.lesson && <><Lines key={level.id} label="After the level: a heading, then up to 3 lines" value={level.lesson} many={4} max={44} set={(lesson) => set({ ...level, lesson })} />
      <button className="btn btn-sm btn-ghost" onClick={() => set({ ...level, lesson: undefined, quiz: undefined })}>Remove the lesson</button></>}
    {!level.lesson && <button className="btn btn-sm" onClick={() => set({ ...level, lesson: ['WHAT TO KNOW', 'Tell something here'] })}>Add a lesson</button>}
    {level.lesson && !q && <button className="btn btn-sm" onClick={() => set({ ...level, quiz: { ask: ['What did you learn?'], answers: ['THIS', 'THAT'], right: 0 } })}>Add a question</button>}
    {q && <>
      <Lines key={`${level.id} ask`} label="Question; the right answer opens the next level" value={q.ask} many={2} max={48} set={(ask) => set({ ...level, quiz: { ...q, ask } })} />
      <div className="gs-form">{q.answers.map((a, i) => <Text key={i} label={`Answer ${i + 1}`} value={a} max={36} set={(v) => set({ ...level, quiz: { ...q, answers: q.answers.map((x, k) => k === i ? v : x) } })} />)}
        <label className="field">Right answer<select value={q.right} onChange={(e) => set({ ...level, quiz: { ...q, right: Number(e.target.value) } })}>{q.answers.map((a, i) => <option key={i} value={i}>{i + 1}: {a}</option>)}</select></label></div>
      <div className="row-actions">
        {q.answers.length < 3 && <button className="btn btn-sm" onClick={() => set({ ...level, quiz: { ...q, answers: [...q.answers, 'SOMETHING ELSE'] } })}>Add an answer</button>}
        <button className="btn btn-sm btn-ghost" onClick={() => set({ ...level, quiz: undefined })}>Remove the question</button></div>
    </>}
    {level.secrets
      ? <>{level.secrets.map((c, i) => <Lines key={`${level.id} ${i}`} label={i ? 'Card behind the secret door' : 'Card for hitting the target'} value={c} many={4} max={44} set={(v) => set({ ...level, secrets: level.secrets!.map((x, k) => k === i ? v : x) })} />)}
        <button className="btn btn-sm btn-ghost" onClick={() => set({ ...level, secrets: undefined })}>Remove the cards</button></>
      : <button className="btn btn-sm" onClick={() => set({ ...level, secrets: [['FIRST CARD', 'Tell something here'], ['SECOND CARD', 'And here']] })}>Add cards for the two secrets</button>}
  </details>
}

const Lines = ({ label, value, many, max, set }: { label: string; value: string[]; many: number; max: number; set: (v: string[]) => void }) =>
  <label className="field">{label} <span className="muted small">(up to {many} lines of {max} letters)</span><textarea rows={Math.min(8, many)} value={value.join('\n')} onChange={(e) => set(e.target.value.split('\n').slice(0, many).map((s) => s.slice(0, max)))} /></label>

/** Makes somebody's own browser game out of a finished one. Everything stays on this computer until it is downloaded. */
export function WebGamePage() {
  const { id = '' } = useParams(), toast = useToast(), known = GAMES.find((g) => g.id === id), shelf = `retropilot.webgame.${id}`
  const [page, setPage] = useState(''), [game, setGame] = useState<WebGame | null>(null), [problem, setProblem] = useState('')
  const [past, setPast] = useState<WebGame[]>([]), [n, setN] = useState(0), [screen, setScreen] = useState(0), [letter, setLetter] = useState('#'), [trial, setTrial] = useState(''), [sure, setSure] = useState<'' | 'fresh' | 'original'>('')
  const fresh = (p: string) => neutral(readGame(p), Math.random().toString(36).slice(2, 8))
  useEffect(() => {
    if (!known) return
    let here = true
    fetch(pageOf(id)).then((r) => { if (!r.ok) throw new Error('The game could not be loaded.'); return r.text() }).then((p) => {
      if (!here) return
      let kept: WebGame | null = null
      try { const s = localStorage.getItem(shelf); if (s) kept = readGame(s) } catch { /* a damaged draft: begin again */ }
      setPage(p); setGame(kept ? dressed(kept, readGame(p)) : fresh(p))
    }).catch((e: unknown) => { if (here) setProblem(errorMessage(e)) })
    return () => { here = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])
  useEffect(() => { if (game && !damage(game)) try { localStorage.setItem(shelf, JSON.stringify(game)) } catch { /* full or forbidden: it can still be downloaded */ } }, [game, shelf])
  const checks = useMemo(() => game?.levels.map(checkLevel) ?? [], [game?.levels])
  if (!known || problem) return <div className="page"><h1>Browser game</h1><Empty>{problem || 'There is no such game.'}</Empty><Link className="btn gs-back" to="/game-studio">Back to Game Studio</Link></div>
  if (!game) return <div className="page"><h1>Browser game</h1><p className="muted">Loading…</p></div>

  const put = (more: Partial<WebGame>) => { setPast((p) => [...p.slice(-49), game]); setGame({ ...game, ...more }) }
  const at = Math.min(n, game.levels.length - 1), level = game.levels[at], check = checks[at] ?? { problems: [], warnings: [] }, screens = [...level.parts, ...level.rooms], scr = Math.min(screen, screens.length - 1)
  const setLevel = (l: WebLevel) => put({ levels: game.levels.map((x, i) => i === at ? l : x) })
  const wrong = damage(game), broken = game.levels.filter((_, i) => checks[i]?.problems.length).map((l) => l.id)
  const file = game.title.split(':')[0].toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'my-game'
  const open = async (f: File | undefined) => { if (!f) return; try { if (f.size > 3e6) throw new Error('This file is too large.'); const g = readGame(await f.text()); put({ ...dressed(g, readGame(page)), try: undefined }); setN(0); setScreen(0); toast(`${g.title} is open`) } catch (e) { toast(errorMessage(e), 'error') } }
  const empty = () => Array.from({ length: HIGH }, (_, y) => (y < 9 ? '.' : '#').repeat(WIDE))
  return (
    <div className="page">
      <Link className="btn btn-ghost gs-back" to="/game-studio">← All games</Link>
      <h1>{game.title || 'Your game'}</h1>
      <Card title="Your own version">
        <p>This began as {known.title}, without its names and brands. Change what you like. It is kept in this browser while you work; download it to keep it for good.</p>
        {wrong && <p role="alert" className="gs-warn">{wrong}</p>}
        {!wrong && broken.length > 0 && <p role="alert" className="gs-warn">Level {broken.join(', ')} can't be finished yet. Look under Levels.</p>}
        <div className="row-actions">
          <button className="btn btn-primary" disabled={!!wrong} onClick={() => setTrial(writeGame(page, { ...game, try: undefined }))}>Play it</button>
          <button className="btn" disabled={!!wrong || broken.length > 0} onClick={() => save(`${file}.html`, writeGame(page, { ...game, try: undefined }), 'text/html')}>Download the game</button>
          <button className="btn btn-ghost" disabled={!!wrong} onClick={() => save(`${file}.json`, JSON.stringify(game, null, 1), 'application/json')}>Download only the data</button>
          <label className="btn btn-ghost gs-file">Open a file<input type="file" accept=".html,.json" onChange={(e) => { void open(e.target.files?.[0]); e.target.value = '' }} /></label>
          <button className="btn btn-ghost" disabled={!past.length} onClick={() => { setGame(past[past.length - 1]); setPast(past.slice(0, -1)) }}>Undo</button>
          {sure ? <><button className="btn btn-danger" onClick={() => { put(sure === 'fresh' ? fresh(page) : { harbor: undefined, ...readGame(page) }); setSure(''); setN(0); setScreen(0) }}>{sure === 'fresh' ? 'Yes, start over' : 'Yes, open the original'}</button><button className="btn btn-ghost" onClick={() => setSure('')}>No</button><span className="muted small">This replaces what you have here. Undo brings it back.</span></>
            : <><button className="btn btn-ghost" onClick={() => setSure('fresh')}>Start over</button><button className="btn btn-ghost" onClick={() => setSure('original')}>Edit the original</button></>}
        </div>
        <ShareWebGame title={game.title} file={file} off={!!wrong || broken.length > 0} page={() => writeGame(page, { ...game, try: undefined })} />
        <details><summary>What you may do with it, and how to take it further</summary>
          <p>The download is one HTML file. It opens with a double click, and you can put it on any web page or game shop that takes HTML games. Nothing in it calls home.</p>
          <p>Engine, levels, pictures and music are under the MIT license: change, publish and sell your version, and leave the license notice at the top of the file in place. Names, story and brands of {known.title} belong to their owners and are not part of that, which is why they were taken out here. “Edit the original” brings them back, for the people they belong to.</p>
          <p>To move it to another machine, start from the same file: the rules are plain JavaScript without a library, apart from the pictures and the sound, and the levels are data. <a href="/games/FORMAT.md" target="_blank" rel="noreferrer">How the data is built</a></p>
        </details>
      </Card>
      {trial && <Card title="Play" actions={<button className="btn btn-ghost" onClick={() => setTrial('')}>Close</button>}>
        <iframe className="gs-trial" title={`${game.title}, playing`} srcDoc={trial} sandbox="allow-scripts" allow="gamepad; autoplay" ref={(f) => f?.focus()} />
        <p className="muted small">Click into the picture first. Arrows or A and D: move. Space: jump. X: attack. C: special. Up: enter a door. P: pause.</p>
      </Card>}

      <Card title="Names and story">
        <div className="gs-form">
          <Text label="Title (a colon starts the second line)" value={game.title} max={70} set={(title) => put({ title })} />
          {[0, 1].map((i) => <Text key={i} label={`Line ${i + 1} at the bottom`} value={game.credits[i] ?? ''} max={52} set={(v) => put({ credits: [0, 1].map((k) => k === i ? v : game.credits[k] ?? '') })} />)}
        </div>
        <Lines label="Story" value={game.story} many={10} max={44} set={(story) => put({ story })} />
      </Card>
      <Card title="The ferry">
        <label className="gs-check"><input type="checkbox" checked={!!game.harbor} onChange={(e) => put({ harbor: e.target.checked ? readGame(page).harbor && neutral(readGame(page), 'x').harbor : undefined })} />The game begins with a ferry trip, and levels with the harbor look show the ferry and its hall</label>
        {game.harbor && <><Text label="Name on the ferry and the hall" value={game.harbor.sign} max={24} set={(sign) => put({ harbor: { ...game.harbor!, sign } })} />
          <Lines label="What is told on the way" value={game.harbor.lines} many={4} max={40} set={(l) => put({ harbor: { ...game.harbor!, lines: l } })} /></>}
      </Card>
      <Card title="Banners in the background">
        <Lines label="One banner in each line; they repeat through the levels" value={game.banners ?? []} many={BANNERS} max={BANNER_WIDE} set={(banners) => put({ banners })} />
      </Card>
      <Card title="Heroes">
        {game.heroes.map((h, i) => { const set = (m: Partial<typeof h>) => put({ heroes: game.heroes.map((x, k) => k === i ? { ...x, ...m } : x) }); return <div key={i}>
          <div className="gs-form"><Text label={`Hero ${i + 1}`} value={h.name} max={8} set={(name) => set({ name })} /><Text label="Role" value={h.role} max={24} set={(role) => set({ role })} /><Text label="What this hero knows about" value={h.knows ?? ''} max={48} set={(v) => set({ knows: v || undefined })} />
            <label className="field">Weapon<select value={h.weapon} onChange={(e) => set({ weapon: e.target.value })}><option value="blaster">Blaster: straight and far</option><option value="boomerang">Boomerang: comes back with items</option><option value="plane">Paper planes: steer toward the target</option></select></label>
            <label className="field">Special<select value={h.special} onChange={(e) => set({ special: e.target.value })}><option value="slow">Slows everything down</option><option value="reveal">Shows hidden things</option><option value="agents">Helpers bring items</option></select></label></div>
          <Lines label="On the card" value={h.lines} many={4} max={23} set={(lines) => set({ lines })} />
          {h.look && <HeroPainter name={h.name} look={h.look} set={(look) => set({ look })} />}
          <div className="row-actions"><button className="btn btn-sm btn-ghost" disabled={game.heroes.length < 2} aria-label={`Remove ${h.name}`} onClick={() => put({ heroes: game.heroes.filter((_, k) => k !== i) })}>Remove this hero</button></div></div> })}
        <button className="btn btn-sm" disabled={game.heroes.length >= HEROES} onClick={() => put({ heroes: moreHeroes(game) })}>Add a hero</button>
      </Card>
      <Card title="Levels">
        <div className="gs-tabs" role="group" aria-label="Level">{game.levels.map((l, i) => <button key={i} className={`btn btn-sm ${i === at ? 'btn-primary' : ''}`} aria-pressed={i === at} onClick={() => { setN(i); setScreen(0) }}>{l.id}{checks[i]?.problems.length ? ' !' : ''}</button>)}</div>
        <div className="gs-form"><Text label="Name" value={level.name} max={40} set={(name) => setLevel({ ...level, name })} />
          <label className="field">Look<select value={level.theme} onChange={(e) => setLevel({ ...level, theme: e.target.value })}>{THEMES.map(([v, s]) => <option key={v} value={v}>{s}</option>)}</select></label>
          <label className="field">Music<select value={level.music} onChange={(e) => setLevel({ ...level, music: e.target.value })}>{Object.keys(game.music).map((m) => <option key={m}>{m}</option>)}</select></label></div>
        <Lines label="Billboards from left to right; | begins the second line" value={level.signs} many={40} max={29} set={(signs) => setLevel({ ...level, signs })} />
        <Lesson level={level} set={setLevel} />
        <div className="gs-tabs" role="group" aria-label="Screen">{screens.map((_, i) => <button key={i} className={`btn btn-sm ${i === scr ? 'btn-primary' : 'btn-ghost'}`} aria-pressed={i === scr} onClick={() => setScreen(i)}>{i < level.parts.length ? i + 1 : `Room ${i - level.parts.length + 1}`}</button>)}</div>
        <div className="gs-blocks" role="group" aria-label="What to draw">{TOOLS.map(([l, name]) => <button key={l} className={l === letter ? 'on' : ''} aria-pressed={l === letter} onClick={() => setLetter(l)}><span className="gs-chip" aria-hidden="true" style={{ background: colors(l)[0] || '#15151c', color: colors(l)[1] ?? '#000' }}>{'.#B='.includes(l) ? '' : SHOWN[l] ?? l}</span>{name}</button>)}</div>
        <Map level={level} screen={scr} letter={letter} put={(dots) => setLevel(dots.reduce((l, [x, y]) => paint(l, scr, x, y, letter), level))} />
        <div role="status">{check.problems.map((s) => <p key={s} className="gs-warn">{s}</p>)}{check.warnings.map((s) => <p key={s} className="muted">{s}</p>)}{!check.problems.length && <p className="muted">The exit can be reached from everywhere, with jumps of at most 4 blocks wide and 3 high.</p>}</div>
        <div className="row-actions">
          <button className="btn" disabled={!!wrong || check.problems.length > 0} onClick={() => setTrial(writeGame(page, { ...game, try: at }))}>Try level {level.id}</button>
          <button className="btn btn-ghost" disabled={level.parts.length >= 20 || scr >= level.parts.length - 1} onClick={() => { const parts = [...level.parts]; parts.splice(scr + 1, 0, empty()); setLevel({ ...level, parts }); setScreen(scr + 1) }}>Add a screen after this one</button>
          <button className="btn btn-ghost" disabled={level.parts.length < 2 || scr >= level.parts.length || /[PE]/.test(level.parts[scr]?.join('') ?? '')} onClick={() => { setLevel({ ...level, parts: level.parts.filter((_, i) => i !== scr) }); setScreen(Math.max(0, scr - 1)) }}>Remove this screen</button>
        </div>
      </Card>
      <Card title="Other texts">
        <div className="gs-form">{Object.entries({ f: 'Speed', x: 'Shield', r: 'Helper robot', c: 'Extra life' }).map(([k, label]) => <Text key={k} label={label} value={game.items[k].name} max={48} set={(name) => put({ items: { ...game.items, [k]: { name } } })} />)}
          {TEXTS.filter(([, , many]) => !many).map(([k, label, , wide]) => <Text key={k} label={label} value={game.texts[k] as string} max={wide} set={(v) => put({ texts: { ...game.texts, [k]: v } })} />)}</div>
        {TEXTS.filter(([, , many]) => many).map(([k, label, many, wide]) => <Lines key={k} label={label} value={game.texts[k] as string[]} many={many} max={wide} set={(v) => put({ texts: { ...game.texts, [k]: v } })} />)}
      </Card>
    </div>
  )
}
