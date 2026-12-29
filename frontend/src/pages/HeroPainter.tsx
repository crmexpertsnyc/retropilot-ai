import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { filled, line } from '../services/sprites'
import { PAINT, TALLEST } from '../services/webGame'
import type { WebLook } from '../services/webGame'

const SIZE = 18, WIDE = 16, DEEP = 16
const LEGS = { broad: ['....bbbbbbb.....', '....bbb.bbb.....', '....bbb.bbb.....', '....0000.0000...'], slim: ['.....bbbbb......', '.....bb.bb......', '.....bb.bb......', '.....00.000.....'] }
const color = (c: string) => PAINT.find(([l]) => l === c)?.[2] ?? '#000'

/** Draws the head and body of a hero dot by dot; the legs, arms and all movements follow from the choices below. */
export function HeroPainter({ name, look, set }: { name: string; look: WebLook; set: (look: WebLook) => void }) {
  const ref = useRef<HTMLCanvasElement>(null), last = useRef<[number, number] | null>(null), stroke = useRef<string[] | null>(null)
  const [ink, setInk] = useState('7'), [fill, setFill] = useState(false), [at, setAt] = useState<[number, number]>([7, 5]), [draft, setDraft] = useState<string[] | null>(null)
  const rows = draft ?? [...look.head, ...look.body]
  const legs = LEGS[look.build], full = [...rows, legs[0], ...Array<string>(look.tall).fill(legs[1]), ...legs.slice(1)]
  useEffect(() => {
    const pen = ref.current?.getContext('2d')
    if (!pen) return
    pen.fillStyle = '#26304d'; pen.fillRect(0, 0, WIDE * SIZE, full.length * SIZE)
    full.forEach((r, y) => [...r].forEach((c, x) => { if (c !== '.') { pen.globalAlpha = y < DEEP ? 1 : .55; pen.fillStyle = color(y >= DEEP && c === 'b' ? look.trousers : c); pen.fillRect(x * SIZE, y * SIZE, SIZE, SIZE); pen.globalAlpha = 1 } }))
    pen.strokeStyle = 'rgba(255,255,255,.14)'
    for (let x = 0; x <= WIDE; x++) pen.strokeRect(x * SIZE + .5, 0, 0, DEEP * SIZE)
    for (let y = 0; y <= DEEP; y++) pen.strokeRect(0, y * SIZE + .5, WIDE * SIZE, 0)
    pen.strokeStyle = '#fff'; pen.strokeRect(at[0] * SIZE + 1, at[1] * SIZE + 1, SIZE - 2, SIZE - 2)
  })
  const keep = (r: string[]) => set({ ...look, head: r.slice(0, 10), body: r.slice(10) })
  const dots = (r: string[], way: [number, number][]) => way.reduce((a, [x, y]) => a.map((s, j) => j === y ? s.slice(0, x) + ink + s.slice(x + 1) : s), r)
  const where = (e: PointerEvent<HTMLCanvasElement>): [number, number] => { const b = e.currentTarget.getBoundingClientRect(); return [Math.max(0, Math.min(WIDE - 1, Math.floor((e.clientX - b.left) / b.width * WIDE))), Math.max(0, Math.min(DEEP - 1, Math.floor((e.clientY - b.top) / b.height * full.length)))] }
  const done = () => { if (stroke.current) keep(stroke.current); stroke.current = null; last.current = null; setDraft(null) }
  const key = (e: KeyboardEvent) => {
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]
    if (d) setAt([Math.max(0, Math.min(WIDE - 1, at[0] + d[0])), Math.max(0, Math.min(DEEP - 1, at[1] + d[1]))])
    else if (e.key === ' ' || e.key === 'Enter') keep(fill ? filled(rows, at[0], at[1], ink) : dots(rows, [at]))
    else return
    e.preventDefault()
  }
  const Pick = ({ label, of }: { label: string; of: 'sleeve' | 'hand' | 'trousers' }) => <label className="field">{label}<select value={look[of]} onChange={(e) => set({ ...look, [of]: e.target.value })}>{PAINT.map(([l, n]) => <option key={l} value={l}>{n}</option>)}</select></label>
  return <details><summary>Draw {name || 'this hero'}</summary>
    <div className="wg-hero">
      <canvas ref={ref} width={WIDE * SIZE} height={full.length * SIZE} tabIndex={0} role="application" onKeyDown={key}
        aria-label={`Picture of ${name}. Column ${at[0] + 1}, row ${at[1] + 1}: ${PAINT.find(([l]) => l === rows[at[1]][at[0]])?.[1] ?? 'see-through'}. Arrow keys move, space draws.`}
        onPointerDown={(e) => { const p = where(e); setAt(p); if (fill) { keep(filled(rows, p[0], p[1], ink)); return } e.currentTarget.setPointerCapture(e.pointerId); last.current = p; stroke.current = dots(rows, [p]); setDraft(stroke.current) }}
        onPointerMove={(e) => { if (!last.current || !stroke.current) return; const p = where(e); stroke.current = dots(stroke.current, line(...last.current, ...p) as [number, number][]); last.current = p; setAt(p); setDraft(stroke.current) }}
        onPointerUp={done} onPointerCancel={done} />
      <div className="grow">
        <div className="wg-inks" role="group" aria-label="Color">{[...PAINT, ['.', 'See-through', 'transparent'] as const].map(([l, n, c]) => <button key={l} type="button" title={n} aria-label={n} aria-pressed={ink === l} className={ink === l ? 'on' : ''} style={{ background: c }} onClick={() => setInk(l)}>{l === '.' ? '×' : ''}</button>)}</div>
        <label className="gs-check"><input type="checkbox" checked={fill} onChange={(e) => setFill(e.target.checked)} />Fill an area</label>
        <div className="gs-form">
          <label className="field">Build<select value={look.build} onChange={(e) => set({ ...look, build: e.target.value as WebLook['build'] })}><option value="broad">Broad</option><option value="slim">Slim</option></select></label>
          <label className="field">Height<select value={look.tall} onChange={(e) => set({ ...look, tall: Number(e.target.value) })}>{Array.from({ length: TALLEST + 1 }, (_, n) => <option key={n} value={n}>{['Small', 'A little taller', 'Middle', 'Tall', 'Tallest'][n]}</option>)}</select></label>
          <Pick label="Sleeves" of="sleeve" /><Pick label="Hands" of="hand" /><Pick label="Trousers" of="trousers" />
        </div>
        <p className="muted small">You draw the head and the body. The legs below and all movements follow by themselves. Height changes only the look, so the levels stay fair. “Light skin” is no color of the C64; a C64 version would use light red.</p>
      </div>
    </div>
  </details>
}
