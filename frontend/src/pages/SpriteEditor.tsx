import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { COLOR_NAMES, filled, flipped, line, moved, ownPictures, withDot } from '../services/sprites'
import type { Dot, Drawings, Picture } from '../services/sprites'

const CELL = 12 // a dot of a C64 picture in many colors is twice as wide as high

function paint(canvas: HTMLCanvasElement, rows: string[], of: (dot: string) => string, size: number, grid: boolean) {
  const pen = canvas.getContext('2d')!
  canvas.width = rows[0].length * size * 2
  canvas.height = rows.length * size
  pen.fillStyle = '#000'
  pen.fillRect(0, 0, canvas.width, canvas.height)
  rows.forEach((r, y) => [...r].forEach((dot, x) => {
    if (dot !== '.') { pen.fillStyle = of(dot); pen.fillRect(x * size * 2, y * size, size * 2, size) }
  }))
  if (!grid) return
  pen.strokeStyle = 'rgba(255,255,255,.16)'
  for (let x = 0; x <= rows[0].length; x++) { pen.beginPath(); pen.moveTo(x * size * 2 + .5, 0); pen.lineTo(x * size * 2 + .5, canvas.height); pen.stroke() }
  for (let y = 0; y <= rows.length; y++) { pen.beginPath(); pen.moveTo(0, y * size + .5); pen.lineTo(canvas.width, y * size + .5); pen.stroke() }
}

function Preview({ rows, of, size }: { rows: string[]; of: (dot: string) => string; size: number }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => { if (ref.current) paint(ref.current, rows, of, size, false) })
  return <canvas ref={ref} aria-hidden="true" />
}

/** Draw the people and things of a game again, and choose their colors. */
export function SpriteEditor({ from, busy, save, onDirty }: {
  from: Drawings; busy: boolean; save: (sprites: Record<string, string>, colors: Record<string, number>) => Promise<void>; onDirty: (dirty: boolean) => void
}) {
  const [art, setArt] = useState(from.pictures)
  const [colors, setColors] = useState(from.colors)
  const [picked, setPicked] = useState(from.pictures[0].id)
  const [dot, setDot] = useState<Dot>('2')
  const [fill, setFill] = useState(false)
  const [past, setPast] = useState<{ art: Picture[]; colors: Drawings['colors'] }[]>([])
  const [at, setAt] = useState<[number, number]>([0, 0])
  const [keys, setKeys] = useState(false)
  const last = useRef<[number, number] | null>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const pic = art.find((p) => p.id === picked)!
  const wide = pic.rows[0].length

  const paintOf = (p: Picture) => {
    const color = (id: string) => from.palette[colors.find((c) => c.id === id)!.color]
    return (d: string) => color(d === '1' ? from.shared[0] : d === '3' ? from.shared[1] : p.color)
  }
  const whole = (p: Picture) => {
    const rows = [...p.rows, ...(art.find((x) => x.id === p.below)?.rows ?? [])]
    return p.mirror ? rows.map((r) => r + [...r].reverse().join('')) : rows
  }
  useEffect(() => {
    if (!canvas.current) return
    paint(canvas.current, pic.rows, paintOf(pic), CELL, true)
    if (keys) {
      const pen = canvas.current.getContext('2d')!
      pen.strokeStyle = '#fff'
      pen.lineWidth = 2
      pen.strokeRect(at[0] * CELL * 2 + 1, at[1] * CELL + 1, CELL * 2 - 2, CELL - 2)
    }
  })

  const remember = () => { setPast((p) => [...p.slice(-49), { art, colors }]); onDirty(true) }
  const put = (change: (rows: string[]) => string[]) => setArt((a) => a.map((p) => p.id === picked ? { ...p, rows: change(p.rows) } : p))
  const act = (change: (rows: string[]) => string[]) => { remember(); put(change) }
  const where = (e: PointerEvent<HTMLCanvasElement>): [number, number] => {
    const box = e.currentTarget.getBoundingClientRect()
    return [Math.floor((e.clientX - box.left) / box.width * wide), Math.floor((e.clientY - box.top) / box.height * pic.rows.length)]
  }
  const down = (e: PointerEvent<HTMLCanvasElement>) => {
    const [x, y] = where(e)
    setKeys(false)
    remember()
    if (fill) { put((r) => filled(r, x, y, dot)); return }
    e.currentTarget.setPointerCapture(e.pointerId)
    last.current = [x, y]
    put((r) => withDot(r, x, y, dot))
  }
  const move = (e: PointerEvent<HTMLCanvasElement>) => {
    if (!last.current) return
    const to = where(e), way = line(...last.current, ...to)
    last.current = to
    put((r) => way.reduce((rows, [x, y]) => withDot(rows, x, y, dot), r))
  }
  const key = (e: KeyboardEvent) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]
    if (step) setAt(([x, y]) => [Math.max(0, Math.min(wide - 1, x + step[0])), Math.max(0, Math.min(pic.rows.length - 1, y + step[1]))])
    else if (e.key === ' ' || e.key === 'Enter') act((r) => (fill ? filled : withDot)(r, at[0], at[1], dot))
    else return
    setKeys(true)
    e.preventDefault()
  }
  const undo = () => {
    const was = past[past.length - 1]
    setArt(was.art); setColors(was.colors); setPast(past.slice(0, -1)); onDirty(past.length > 1)
  }
  const recolor = (id: string, color: number) => { remember(); setColors(colors.map((c) => c.id === id ? { ...c, color } : c)) }
  const own = colors.find((c) => c.id === pic.color)!
  const [dark, light] = from.shared.map((id) => colors.find((c) => c.id === id)!)
  const brushes: [Dot, string, string][] = [
    ['2', own.label, from.palette[own.color]], ['1', dark.label, from.palette[dark.color]], ['3', light.label, from.palette[light.color]], ['.', 'See-through', '#000'],
  ]
  const active = dot === '.' ? null : dot === '1' ? dark : dot === '3' ? light : own
  const changed = Object.fromEntries(colors.filter((c, i) => !c.fixed && c.color !== from.colors[i].color).map((c) => [c.id, c.color]))

  return (
    <div className="gs-sprites">
      <div className="gs-pics" role="group" aria-label="Pictures">
        {art.map((p) => (
          <button key={p.id} type="button" className={p.id === picked ? 'on' : ''} aria-pressed={p.id === picked} onClick={() => { setPicked(p.id); setAt([0, 0]) }}>
            <Preview rows={whole(p)} of={paintOf(p)} size={p.rows.length > 21 ? 1 : 2} /><span>{p.label}</span></button>))}
      </div>
      <h3>{pic.label}</h3>
      {pic.mirror && <p className="muted small">You draw the left half. The right half is its mirror.</p>}
      <div className="gs-draw">
        <canvas ref={canvas} className="gs-grid" tabIndex={0} role="img"
          aria-label={`${pic.label}, ${wide} by ${pic.rows.length} dots. Arrow keys move, space draws.`} onPointerDown={down} onPointerMove={move}
          onPointerUp={() => { last.current = null }} onPointerCancel={() => { last.current = null }} onKeyDown={key} />
        <div>
          <Preview rows={whole(pic)} of={paintOf(pic)} size={pic.rows.length > 21 ? 3 : 5} />
          <div className="gs-brushes" role="group" aria-label="Draw with">
            {brushes.map(([d, label, hex]) => <button key={d} type="button" className={d === dot ? 'on' : ''} aria-pressed={d === dot} onClick={() => setDot(d)}><i style={{ background: hex }} />{label}</button>)}
          </div>
          <label className="gs-check"><input type="checkbox" checked={fill} onChange={(e) => setFill(e.target.checked)} />Fill whole areas</label>
          {active && !active.fixed && <>
            <p className="small">Color of “{active.label}”{active !== own ? ', in all pictures' : ''}:</p>
            <div className="gs-swatches" role="group" aria-label={`Color of ${active.label}`}>
              {from.palette.map((hex, i) => <button key={i} type="button" style={{ background: hex }} title={COLOR_NAMES[i]} aria-label={COLOR_NAMES[i]} aria-pressed={i === active.color} className={i === active.color ? 'on' : ''} onClick={() => recolor(active.id, i)} />)}
            </div></>}
        </div>
      </div>
      <div className="row-actions">
        <button type="button" className="btn btn-sm" onClick={() => act((r) => moved(r, -1, 0))}>← Move</button>
        <button type="button" className="btn btn-sm" onClick={() => act((r) => moved(r, 1, 0))}>Move →</button>
        <button type="button" className="btn btn-sm" onClick={() => act((r) => moved(r, 0, -1))}>Move ↑</button>
        <button type="button" className="btn btn-sm" onClick={() => act((r) => moved(r, 0, 1))}>Move ↓</button>
        <button type="button" className="btn btn-sm" onClick={() => act(flipped)}>Mirror</button>
        <button type="button" className="btn btn-sm" onClick={() => act((r) => r.map((x) => '.'.repeat(x.length)))}>Clear</button>
        <button type="button" className="btn btn-sm" disabled={pic.rows.join() === pic.original.join()} onClick={() => act(() => pic.original)}>The original picture</button>
        <button type="button" className="btn btn-sm" disabled={!past.length} onClick={undo}>Undo</button>
      </div>
      <div className="row-actions">
        <button type="button" className="btn btn-primary" disabled={busy || !past.length} onClick={() => void save(ownPictures(art), changed).catch(() => undefined)}>Save pictures and colors</button>
      </div>
    </div>
  )
}
