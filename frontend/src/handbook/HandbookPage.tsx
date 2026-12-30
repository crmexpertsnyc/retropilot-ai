import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { INKS, INK_NAMES } from '../components/DrawEditors'
import { Card, Empty } from '../components/common'
import { useToast } from '../components/Toasts'
import { BASIC, FILES, HISTORY, INSIDE, KEYS, POKES, WORDS } from './facts'
import type { Row } from './facts'
import { Quiz } from './Quiz'
import './handbook.css'

const PARTS: { id: string; label: string; intro: string; rows: Row[]; mono?: boolean }[] = [
  { id: 'basic', label: 'BASIC', intro: 'The words the C64 understands when you switch it on. Try the examples in Byte School or on the C64.', rows: BASIC, mono: true },
  { id: 'pokes', label: 'Tricks', intro: 'Short lines that change something at once. They are gone when you switch the C64 off.', rows: POKES, mono: true },
  { id: 'keys', label: 'Keys', intro: 'Keys that do something special.', rows: KEYS },
  { id: 'files', label: 'Files', intro: 'What the letters after a file name mean.', rows: FILES },
  { id: 'inside', label: 'Inside', intro: 'What is in the case.', rows: INSIDE },
  { id: 'history', label: 'History', intro: 'From 1981 until now.', rows: HISTORY },
  { id: 'words', label: 'Words', intro: 'Words you meet on forums and in magazines.', rows: WORDS },
]
const fits = (r: Row, q: string) => `${r.name} ${r.text} ${r.code ?? ''}`.toLowerCase().includes(q)

function Rows({ rows, mono }: { rows: Row[]; mono?: boolean }) {
  return <dl className="hb-rows">{rows.map((r) => (
    <div key={r.name}><dt className={mono ? 'mono' : ''}>{r.name}</dt><dd>{r.text}{r.code && <pre>{r.code}</pre>}</dd></div>))}</dl>
}

function Colors() {
  const toast = useToast()
  const [border, setBorder] = useState(14)
  const [back, setBack] = useState(6)
  const line = `POKE 53280,${border}:POKE 53281,${back}`
  const pick = (label: string, value: number, set: (n: number) => void) => (
    <fieldset className="look-row"><legend>{label}: {INK_NAMES[value]} ({value})</legend>
      <div className="hb-inks">{INKS.map((c, i) => <button key={c} aria-label={`${INK_NAMES[i]}, ${i}`} aria-pressed={i === value} title={`${INK_NAMES[i]}, ${i}`} style={{ background: c }} className={i === value ? 'on' : ''} onClick={() => set(i)} />)}</div></fieldset>)
  return (
    <Card title="Colours">
      <p className="muted small">Pick a border and a background, and type the line on the C64.</p>
      <div className="hb-colors">
        <div className="hb-screen" style={{ background: INKS[back], borderColor: INKS[border], color: INKS[back === 14 ? 1 : 14] }}>READY.</div>
        <div>{pick('Border', border, setBorder)}{pick('Background', back, setBack)}
          <p><code>{line}</code> <button className="btn btn-sm" onClick={() => navigator.clipboard.writeText(line).then(() => toast('Copied', 'ok')).catch(() => toast('This browser does not allow copying here', 'error'))}>Copy</button></p></div>
      </div>
    </Card>)
}

export function HandbookPage() {
  const [params, setParams] = useSearchParams()
  const [q, setQ] = useState('')
  const part = params.get('part') ?? 'basic'
  const words = q.trim().toLowerCase()
  const found = words ? PARTS.map((p) => ({ ...p, rows: p.rows.filter((r) => fits(r, words)) })).filter((p) => p.rows.length) : []
  const open = PARTS.find((p) => p.id === part)
  return (
    <div className="page">
      <div className="page-head"><h1>C64 handbook</h1></div>
      <input className="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search: border, joystick, D64" aria-label="Search the handbook" />
      {words ? (found.length ? found.map((p) => <Card key={p.id} title={p.label}><Rows rows={p.rows} mono={p.mono} /></Card>) : <Empty>Nothing about “{q.trim()}” in here. The command bar on Home can answer questions too.</Empty>) : <>
        <div className="hb-parts" role="group" aria-label="Parts">{[...PARTS.map((p) => [p.id, p.label]), ['colors', 'Colours'], ['quiz', 'Quiz']].map(([id, label]) => (
          <button key={id} className={`chip ${id === part ? 'on' : ''}`} aria-pressed={id === part} onClick={() => setParams({ part: id }, { replace: true })}>{label}</button>))}</div>
        {part === 'quiz' ? <Quiz /> : part === 'colors' ? <Colors /> : open && <Card title={open.label}><p className="muted">{open.intro}</p><Rows rows={open.rows} mono={open.mono} /></Card>}
      </>}
    </div>
  )
}
