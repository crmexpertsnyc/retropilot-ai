import { useCallback, useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { INKS, INK_NAMES } from '../components/DrawEditors'
import { Card } from '../components/common'
import { UPPER_SET } from '../services/petscii'
import { line } from '../services/sprites'
import { DRUMS, EXAMPLES, NOTES, STEPS, emptyTune, noiseOf, playStep, readTune, wav } from './music'
import type { Tune } from './music'
import './toys.css'

const saveFile = (blob: Blob, name: string) => {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob); a.download = name; a.click()
  window.setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}
const savePicture = (canvas: HTMLCanvasElement | null, name: string) => canvas?.toBlob((b) => b && saveFile(b, name))
const kept = (key: string) => { try { return localStorage.getItem(key) } catch { return null } }
const keep = (key: string, value: string) => { try { localStorage.setItem(key, value) } catch { /* private window */ } }
const withFont = (draw: () => void) => { void document.fonts.load('8px unscii8').finally(draw) }

function Inks({ label, value, onChange }: { label: string; value: number; onChange: (n: number) => void }) {
  return <div className="toy-inks" role="group" aria-label={label}><span className="muted small">{label}</span>{INKS.map((c, i) => (
    <button key={c} className={i === value ? 'on' : ''} style={{ background: c }} aria-label={INK_NAMES[i]} title={INK_NAMES[i]} aria-pressed={i === value} onClick={() => onChange(i)} />))}</div>
}

function Music() {
  const [tune, setTune] = useState<Tune>(() => readTune(kept('c64.toys.tune')) ?? EXAMPLES[0].tune)
  const [at, setAt] = useState(-1)
  const [playing, setPlaying] = useState(false)
  const live = useRef(tune)
  useEffect(() => { live.current = tune; keep('c64.toys.tune', JSON.stringify(tune)) }, [tune])
  useEffect(() => {
    if (!playing) return
    const ctx = new AudioContext(), noise = noiseOf(ctx)
    let step = 0, next = ctx.currentTime + 0.06
    const shown: [number, number][] = []
    const t = window.setInterval(() => {
      while (next < ctx.currentTime + 0.12) { playStep(ctx, ctx.destination, live.current, step, next, noise); shown.push([next, step]); next += 15 / live.current.bpm; step = (step + 1) % STEPS }
      while (shown.length && shown[0][0] <= ctx.currentTime) setAt(shown.shift()![1])
    }, 25)
    return () => { window.clearInterval(t); void ctx.close(); setAt(-1) }
  }, [playing])
  const flip = (part: 'notes' | 'drums', r: number, c: number) => setTune({ ...tune, [part]: tune[part].map((line, i) => (i === r ? line.map((v, j) => (j === c ? !v : v)) : line)) })
  const save = async () => {
    const rounds = 4, long = (15 / tune.bpm) * STEPS * rounds + 0.5, ctx = new OfflineAudioContext(1, Math.ceil(long * 44100), 44100), noise = noiseOf(ctx)
    for (let i = 0; i < STEPS * rounds; i++) playStep(ctx, ctx.destination, tune, i % STEPS, (i * 15) / tune.bpm, noise)
    saveFile(new Blob([wav((await ctx.startRendering()).getChannelData(0), 44100)], { type: 'audio/wav' }), 'my-tune.wav')
  }
  const track = (label: string, cells: boolean[], onFlip: (c: number) => void, kind: string) => (
    <div key={label} className="tune-row" role="group" aria-label={label}><span>{label}</span>{cells.map((on, c) => (
      <button key={c} className={`${kind} ${on ? 'on' : ''} ${c === at ? 'step-now' : ''} ${c % 4 === 0 ? 'beat' : ''}`} aria-label={`${label}, step ${c + 1}`} aria-pressed={on} onClick={() => onFlip(c)} />))}</div>)
  return (
    <Card title="Tune maker">
      <p className="muted small">Click the squares. It plays round and round while you change it. An idea of the C64's sound, made by your browser.</p>
      <div className="row-actions">
        <button className="btn btn-primary" onClick={() => setPlaying(!playing)}>{playing ? 'Stop' : 'Play'}</button>
        <label className="toggle">Speed <input type="range" min={60} max={200} value={tune.bpm} onChange={(e) => setTune({ ...tune, bpm: Number(e.target.value) })} /> {tune.bpm}</label>
        <label className="toggle">Sound <select value={tune.voice} onChange={(e) => setTune({ ...tune, voice: e.target.value as OscillatorType })}><option value="square">Pulse</option><option value="sawtooth">Saw</option><option value="triangle">Triangle</option></select></label>
      </div>
      <div className="tune"><div>
        {NOTES.map((n, r) => track(n, tune.notes[r], (c) => flip('notes', r, c), 'note'))}
        <div className="tune-row tune-bass" role="group" aria-label="Bass"><span>Bass</span>{tune.bass.map((n, c) => (
          <button key={c} className={`${n ? 'on' : ''} ${c === at ? 'step-now' : ''} ${c % 4 === 0 ? 'beat' : ''}`} aria-label={`Bass, step ${c + 1}: ${n ? BASS[n] : 'silent'}`} onClick={() => setTune({ ...tune, bass: tune.bass.map((v, i) => (i === c ? NEXT_BASS[v] ?? 0 : v)) })}>{n ? BASS[n] : ''}</button>))}</div>
        {DRUMS.map((n, r) => track(n, tune.drums[r], (c) => flip('drums', r, c), 'drum'))}
      </div></div>
      <div className="row-actions">
        {EXAMPLES.map((x) => <button key={x.name} className="btn btn-sm" onClick={() => setTune(x.tune)}>{x.name}</button>)}
        <button className="btn btn-ghost btn-sm" onClick={() => setTune({ ...emptyTune(), bpm: tune.bpm, voice: tune.voice })}>Clear</button>
        <button className="btn btn-ghost btn-sm" onClick={() => void save()}>Save as a sound file</button>
      </div>
    </Card>)
}
const BASS: Record<number, string> = { 1: 'C', 3: 'D', 5: 'E', 6: 'F', 8: 'G', 10: 'A', 13: 'C+' }
const NEXT_BASS: Record<number, number> = { 0: 1, 1: 3, 3: 5, 5: 6, 6: 8, 8: 10, 10: 13, 13: 0 }

const PW = 40, PH = 25
type Picture = { chars: number[]; inks: number[]; back: number; border: number }
const blank = (): Picture => ({ chars: Array(PW * PH).fill(32), inks: Array(PW * PH).fill(14), back: 6, border: 14 })
function readPicture(): Picture {
  try {
    const p = JSON.parse(kept('c64.toys.petscii') || 'null') as Picture | null
    const ok = (l: unknown, most: number) => Array.isArray(l) && l.length === PW * PH && l.every((n) => Number.isInteger(n) && n >= 0 && n < most)
    if (p && ok(p.chars, 256) && ok(p.inks, 16)) return { ...p, back: (Number(p.back) || 0) & 15, border: (Number(p.border) || 0) & 15 }
  } catch { /* start again */ }
  return blank()
}
const PICK = [160, 32, ...Array.from({ length: 63 }, (_, i) => 65 + i), ...Array.from({ length: 63 }, (_, i) => i + 1).filter((c) => c !== 32), 0]

function Petscii() {
  const [pic, setPic] = useState(readPicture)
  const [undo, setUndo] = useState<Picture[]>([])
  const [ch, setCh] = useState(160)
  const [ink, setInk] = useState(7)
  const [at, setAt] = useState({ x: 0, y: 0 })
  const [focus, setFocus] = useState(false)
  const canvas = useRef<HTMLCanvasElement>(null)
  const last = useRef({ x: 0, y: 0 })
  const draw = useCallback(() => {
    const g = canvas.current?.getContext('2d')
    if (!g) return
    g.fillStyle = INKS[pic.border]; g.fillRect(0, 0, 768, 544)
    g.save(); g.translate(64, 72); g.fillStyle = INKS[pic.back]; g.fillRect(0, 0, 640, 400)
    g.font = '16px unscii8, monospace'; g.textBaseline = 'top'
    pic.chars.forEach((c, i) => {
      const x = (i % PW) * 16, y = Math.floor(i / PW) * 16, on = c >= 128
      if (on) { g.fillStyle = INKS[pic.inks[i]]; g.fillRect(x, y, 16, 16) }
      if ((c & 127) !== 32) { g.fillStyle = INKS[on ? pic.back : pic.inks[i]]; g.fillText(UPPER_SET[c & 127], x, y) }
    })
    g.restore()
  }, [pic])
  useEffect(() => { withFont(draw); const t = window.setTimeout(() => keep('c64.toys.petscii', JSON.stringify(pic)), 400); return () => window.clearTimeout(t) }, [draw, pic])
  const before = () => setUndo((u) => [...u.slice(-29), pic])
  const put = (x: number, y: number, c = ch) => setPic((p) => { const i = y * PW + x; if (p.chars[i] === c && p.inks[i] === ink) return p; const chars = [...p.chars], inks = [...p.inks]; chars[i] = c; inks[i] = ink; return { ...p, chars, inks } })
  const cell = (e: React.PointerEvent) => {
    const r = e.currentTarget.getBoundingClientRect(), x = Math.floor((((e.clientX - r.left) / r.width) * 768 - 64) / 16), y = Math.floor((((e.clientY - r.top) / r.height) * 544 - 72) / 16)
    return x >= 0 && y >= 0 && x < PW && y < PH ? { x, y } : null
  }
  const down = (e: React.PointerEvent) => { const c = cell(e); if (!c) return; e.currentTarget.setPointerCapture(e.pointerId); before(); setAt(c); last.current = c; put(c.x, c.y) }
  const move = (e: React.PointerEvent) => { if (!e.buttons) return; const c = cell(e); if (c && (last.current.x !== c.x || last.current.y !== c.y)) { for (const [x, y] of line(last.current.x, last.current.y, c.x, c.y)) put(x, y); last.current = c; setAt(c) } }
  const key = (e: React.KeyboardEvent) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return
    const d = ({ ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] } as Record<string, number[]>)[e.key]
    const go = (dx: number, dy = 0) => setAt((p) => ({ x: Math.max(0, Math.min(PW - 1, p.x + dx)), y: Math.max(0, Math.min(PH - 1, p.y + dy)) }))
    if (d) { e.preventDefault(); go(d[0], d[1]); return }
    if (e.key === 'Enter') { e.preventDefault(); before(); put(at.x, at.y); return }
    if (e.key === 'Backspace') { e.preventDefault(); before(); const x = Math.max(0, at.x - 1); setAt({ ...at, x }); put(x, at.y, 32); return }
    const code = e.key.length === 1 ? e.key.toUpperCase().charCodeAt(0) : 0
    if (code >= 32 && code < 96) { e.preventDefault(); before(); put(at.x, at.y, code >= 64 ? code - 64 : code); go(1) }
  }
  const change = (part: Partial<Picture>) => { before(); setPic({ ...pic, ...part }) }
  return (
    <Card title="PETSCII pad">
      <p className="muted small">Draw with the C64's own small pictures. Click and drag, or click once and type. It is kept on this device.</p>
      <div className="petscii">
        <div className="petscii-screen">
          <canvas ref={canvas} width={768} height={544} tabIndex={0} role="application" aria-label={`Drawing. Column ${at.x + 1}, row ${at.y + 1}. Arrow keys move, Enter puts the chosen picture, letters type.`}
            onPointerDown={down} onPointerMove={move} onKeyDown={key} onFocus={() => setFocus(true)} onBlur={() => setFocus(false)} />
          {focus && <i style={{ left: `${((64 + at.x * 16) / 768) * 100}%`, top: `${((72 + at.y * 16) / 544) * 100}%` }} />}
        </div>
        <div className="petscii-tools">
          <div className="petscii-pick" role="group" aria-label="Pictures and letters">{PICK.map((c) => (
            <button key={c} className={c === ch ? 'on' : ''} aria-pressed={c === ch} aria-label={c === 160 ? 'Full block' : c === 32 ? 'Eraser' : `Picture ${c}`} title={c === 160 ? 'Full block' : c === 32 ? 'Eraser' : undefined} onClick={() => setCh(c)}>{c === 160 ? '█' : c === 32 ? '' : UPPER_SET[c & 127]}</button>))}</div>
          <Inks label="Ink" value={ink} onChange={setInk} />
          <Inks label="Background" value={pic.back} onChange={(back) => change({ back })} />
          <Inks label="Border" value={pic.border} onChange={(border) => change({ border })} />
          <div className="row-actions">
            <button className="btn btn-sm" disabled={!undo.length} onClick={() => { setPic(undo[undo.length - 1]); setUndo(undo.slice(0, -1)) }}>Undo</button>
            <button className="btn btn-sm" onClick={() => { before(); setPic(blank()) }}>Clear</button>
            <button className="btn btn-primary btn-sm" onClick={() => savePicture(canvas.current, 'petscii.png')}>Save as a picture</button></div>
        </div>
      </div>
    </Card>)
}

const RAMPS: { name: string; back: number; inks: number[] }[] = [
  { name: 'Steel', back: 0, inks: [11, 12, 15, 1, 15, 12, 11, 12] }, { name: 'Sunset', back: 6, inks: [7, 7, 10, 10, 8, 2, 2, 4] },
  { name: 'Ocean', back: 0, inks: [1, 13, 3, 3, 14, 14, 6, 6] }, { name: 'Fire', back: 0, inks: [1, 7, 7, 10, 8, 8, 2, 9] }, { name: 'Forest', back: 0, inks: [1, 13, 13, 5, 5, 13, 5, 11] }]
function Title() {
  const [words, setWords] = useState('MY C64')
  const [ramp, setRamp] = useState(0)
  const [shade, setShade] = useState(true)
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => withFont(() => {
    const c = canvas.current, g = c?.getContext('2d')
    if (!c || !g) return
    const lines = (words || ' ').toUpperCase().split('\n').slice(0, 3), long = Math.max(4, ...lines.map((l) => l.length)), k = 8
    c.width = (long * 8 + 10) * k; c.height = (lines.length * 10 + 8) * k
    const r = RAMPS[ramp]
    g.fillStyle = INKS[r.back]; g.fillRect(0, 0, c.width, c.height)
    g.font = `${8 * k}px unscii8, monospace`; g.textBaseline = 'top'
    lines.forEach((l, n) => {
      const x = Math.round((long - l.length) * 4 + 5) * k, y = (n * 10 + 5) * k
      if (shade) { g.fillStyle = INKS[r.back === 0 ? 6 : 0]; g.fillText(l, x + k, y + k) }
      const fade = g.createLinearGradient(0, y, 0, y + 8 * k)
      r.inks.forEach((i, s) => { fade.addColorStop(s / 8, INKS[i]); fade.addColorStop((s + 0.999) / 8, INKS[i]) })
      g.fillStyle = fade; g.fillText(l, x, y)
    })
  }), [words, ramp, shade])
  return (
    <Card title="Title maker">
      <p className="muted small">Your words in C64 letters, for a stream, a video or a cover.</p>
      <div className="toy-title"><canvas ref={canvas} role="img" aria-label={`${words} in C64 letters`} /></div>
      <label className="field"><span>Words, up to three lines</span><textarea rows={2} maxLength={60} value={words} onChange={(e) => setWords(e.target.value.split('\n').slice(0, 3).map((l) => l.slice(0, 20)).join('\n'))} /></label>
      <div className="row-actions">{RAMPS.map((r, i) => <button key={r.name} className={`chip ${i === ramp ? 'on' : ''}`} aria-pressed={i === ramp} onClick={() => setRamp(i)}>{r.name}</button>)}
        <label className="toggle"><input type="checkbox" checked={shade} onChange={(e) => setShade(e.target.checked)} /> Shadow</label>
        <button className="btn btn-primary btn-sm" onClick={() => savePicture(canvas.current, 'title.png')}>Save as a picture</button></div>
    </Card>)
}

function Maze() {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [lean, setLean] = useState(50)
  const [speed, setSpeed] = useState(6)
  const [ink, setInk] = useState(14)
  const [back, setBack] = useState(6)
  const [run, setRun] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  const cells = useRef<boolean[]>([])
  useEffect(() => {
    const g = canvas.current?.getContext('2d')
    if (!g) return
    const cols = 40, rows = 25
    const show = () => {
      g.fillStyle = INKS[back]; g.fillRect(0, 0, 640, 400); g.strokeStyle = INKS[ink]; g.lineWidth = 4; g.beginPath()
      cells.current.forEach((up, i) => { const x = (i % cols) * 16, y = Math.floor(i / cols) * 16; g.moveTo(x, up ? y + 16 : y); g.lineTo(x + 16, up ? y : y + 16) })
      g.stroke()
    }
    const add = () => { cells.current.push(Math.random() * 100 < lean); if (cells.current.length > cols * rows) cells.current = cells.current.slice(cols) }
    if (!cells.current.length) for (let i = 0; i < 700; i++) add()
    show()
    if (!run) return
    let frame = 0
    const go = () => { for (let i = 0; i < speed; i++) add(); show(); frame = requestAnimationFrame(go) }
    frame = requestAnimationFrame(go)
    return () => cancelAnimationFrame(frame)
  }, [lean, speed, ink, back, run])
  return (
    <Card title="One-line maze">
      <p className="muted small">One of the best-known programs for the C64 is one line long: <code>10 PRINT CHR$(205.5+RND(1));:GOTO 10</code></p>
      <canvas ref={canvas} width={640} height={400} className="toy-maze" style={{ borderColor: INKS[ink] }} role="img" aria-label="A maze of slanted lines that grows" />
      <div className="row-actions"><button className="btn btn-primary" onClick={() => setRun(!run)}>{run ? 'Stop' : 'Run'}</button>
        <label className="toggle">Chance <input type="range" min={5} max={95} value={lean} onChange={(e) => setLean(Number(e.target.value))} /></label>
        <label className="toggle">Speed <input type="range" min={1} max={20} value={speed} onChange={(e) => setSpeed(Number(e.target.value))} /></label></div>
      <Inks label="Lines" value={ink} onChange={setInk} /><Inks label="Background" value={back} onChange={setBack} />
    </Card>)
}

const TOYS = [['tune', 'Tune maker', Music], ['petscii', 'PETSCII pad', Petscii], ['title', 'Title maker', Title], ['maze', 'One-line maze', Maze]] as const
export function ToysPage() {
  const [params, setParams] = useSearchParams()
  const at = TOYS.find(([id]) => id === params.get('toy')) ?? TOYS[0]
  const Toy = at[2]
  return (
    <div className="page">
      <div className="page-head"><h1>Toy box</h1></div>
      <div className="seg" role="group" aria-label="Toys">{TOYS.map(([id, label]) => <button key={id} className={`seg-btn ${id === at[0] ? 'on' : ''}`} aria-pressed={id === at[0]} onClick={() => setParams({ toy: id }, { replace: true })}>{label}</button>)}</div>
      <Toy />
    </div>)
}
