import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { CELL, CELLS, COLS, FEWEST, FEWEST_TANK, LOOKS, MAX_LAPS, MAX_RIVALS, MAX_TRACKS, MOST, MOST_TANK, MOST_TOGETHER, Race, clock, dotsOf, driver, lineOf, lookOf, mirrored, placeName, plainTrack, raced, resized, tileOf, verdict, withPen } from '../services/trackPlan'
import type { Track } from '../services/trackPlan'
import { line } from '../services/sprites'
import type { Drawings } from '../services/sprites'
import { Levels, Num } from './LevelEditor'
import type { LevelEditorProps } from './LevelEditor'

/** Rows that are seen at once. The cars drive up, so the first row is at the bottom. */
const VIEW = 16, HIGH = VIEW * CELL, WIDE = COLS * CELL
const RIVALS = [2, 7, 5, 4, 3, 8, 10]

/** Pictures of cells, kept while the drawings stay the same: a race draws them all again many times a second. */
const kept = new WeakMap<Drawings, Map<string, HTMLCanvasElement>>()
function cell(art: Drawings, rows: string[], look: string, i: number, c: number): HTMLCanvasElement {
  const [name, ends] = tileOf(rows, look, i, c), key = `${name} ${ends} ${look}`
  const all = kept.get(art) ?? new Map<string, HTMLCanvasElement>()
  kept.set(art, all)
  let pic = all.get(key)
  if (!pic) {
    pic = document.createElement('canvas')
    pic.width = pic.height = CELL
    const pen = pic.getContext('2d')!, { ground, one, two, own } = art.looks![look]
    dotsOf(art.tiles![name], ends).forEach((r, y) => [...r].forEach((dot, x) => {
      pen.fillStyle = art.palette[dot === '1' ? one : dot === '2' ? two : dot === '3' ? own[0] : ground]
      pen.fillRect(x * 2, y, 2, 1)
    }))
    all.set(key, pic)
  }
  return pic
}

/** Draws the part of the track that begins `from` dots after the starting line. */
function ground(pen: CanvasRenderingContext2D, art: Drawings, rows: string[], look: string, from: number) {
  for (let i = Math.floor(from / CELL); i * CELL < from + HIGH; i++) {
    const row = (i % rows.length + rows.length) % rows.length
    for (let c = 0; c < COLS; c++) pen.drawImage(cell(art, rows, look, row, c), c * CELL, HIGH - (i + 1) * CELL + from)
  }
}
function car(pen: CanvasRenderingContext2D, art: Drawings, id: string, x: number, y: number, color?: number) {
  const pic = art.pictures.find((p) => p.id === id) ?? art.pictures[0], paint = (c: string) => art.colors.find((k) => k.id === c)!.color
  pic.rows.forEach((r, i) => [...r].forEach((dot, j) => {
    if (dot === '.') return
    pen.fillStyle = art.palette[dot === '1' ? paint(art.shared[0]) : dot === '3' ? paint(art.shared[1]) : color ?? paint(pic.color)]
    pen.fillRect(x * 2 - 12 + j * 2, y - 10 + i, 2, 1)
  }))
}

function Cell({ art, look, letter }: { art: Drawings; look: string; letter: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => { ref.current?.getContext('2d')?.drawImage(cell(art, Array<string>(3).fill(letter.repeat(COLS)), look, 1, 5), 0, 0) }, [art, look, letter])
  return <canvas ref={ref} width={CELL} height={CELL} aria-hidden="true" />
}

/** The whole track, one dot for each cell. A click goes there. */
function Overview({ art, look, rows, at, go }: { art: Drawings; look: string; rows: string[]; at: number; go: (row: number) => void }) {
  const ref = useRef<HTMLCanvasElement>(null), n = rows.length
  useEffect(() => {
    const pen = ref.current?.getContext('2d')
    if (!pen) return
    const { ground: g, one, own } = art.looks![look], color: Record<string, number> = { '.': g, '-': one, i: 1, o: 0, '+': 7, f: 5, w: 6, T: own[0], H: own[0] }
    rows.forEach((r, i) => [...r].forEach((l, c) => { pen.fillStyle = art.palette[color[l]]; pen.fillRect(c, n - 1 - i, 1, 1) }))
    pen.fillStyle = 'rgba(255,255,255,.45)'
    pen.fillRect(0, n - at - VIEW, COLS, 1)
    pen.fillRect(0, n - 1 - at, COLS, 1)
  })
  const to = (e: PointerEvent<HTMLCanvasElement>) => { const box = e.currentTarget.getBoundingClientRect(); go(Math.round((1 - (e.clientY - box.top) / box.height) * n - VIEW / 2)) }
  return <canvas ref={ref} className="gs-map" width={COLS} height={n} aria-hidden="true"
    onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); to(e) }} onPointerMove={(e) => { if (e.buttons) to(e) }} />
}

/** The studio's own driver on this track, at the speed of the game. */
function Watch({ art, look, track, done }: { art: Drawings; look: string; track: Track; done: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [now, setNow] = useState('')
  useEffect(() => {
    const pen = canvas.current?.getContext('2d')
    if (!pen) return
    const r = new Race(track), n = track.rows.length, mine = art.colors.find((c) => c.id === 'player')?.color, colors = RIVALS.filter((c) => c !== mine)
    let begun: number | undefined, frame = requestAnimationFrame(function draw(t) {
      begun ??= t
      if (t - begun > r.steps * 20 + 500) begun = t - r.steps * 20 // the page was asleep
      while (!r.finished && r.steps * 20 < t - begun) r.step(driver(r))
      ground(pen, art, track.rows, look, r.dist - 56)
      const y = (dist: number) => HIGH - 56 - (dist - r.dist)
      r.cars.forEach((c, i) => { if (Math.abs(c.dist - r.dist) < HIGH) car(pen, art, 'rival', c.x, y(c.dist), colors[i]) })
      if (!r.crash || r.crash & 4) car(pen, art, 'car', r.x >> 8, y(r.dist))
      setNow(`${r.finished ? 'Finished: ' : ''}${placeName(r.place)} of ${track.rivals + 1}, lap ${Math.min(r.lap + 1, track.laps)} of ${track.laps}, row ${r.row % n + 1}, ${clock(r.steps)}${r.full ? `, fuel for ${r.tank} rows` : ''}`)
      if (!r.finished) frame = requestAnimationFrame(draw)
    })
    return () => cancelAnimationFrame(frame)
  }, [art, look, track])
  return <>
    <canvas ref={canvas} className="gs-room gs-track" width={WIDE} height={HIGH} role="img" aria-label="The race, driven by the studio" />
    <div className="row-actions"><button type="button" className="btn btn-sm" onClick={done}>Back to drawing</button><span className="muted">{now}</span></div>
  </>
}

function TrackDrawing({ art, look, track, put }: { art: Drawings; look: string; track: Track; put: (values: Partial<Track>) => void }) {
  const { rows } = track, n = rows.length
  const [letter, setLetter] = useState('-')
  const [size, setSize] = useState(1)
  const [part, setPart] = useState(0)
  const [past, setPast] = useState<string[][]>([])
  const [watch, setWatch] = useState(false)
  const [at, setAt] = useState<[number, number]>([10, 2])
  const [keys, setKeys] = useState(false)
  const canvas = useRef<HTMLCanvasElement>(null), last = useRef<[number, number] | null>(null)
  const from = Math.min(part, n - VIEW), row = Math.min(at[1], n - 1)
  const go = (to: number) => setPart(Math.max(0, Math.min(n - VIEW, to)))
  const change = (next: string[]) => { if (next !== rows) { setPast((p) => [...p.slice(-99), rows]); put({ rows: next }) } }
  useEffect(() => {
    const pen = canvas.current?.getContext('2d')
    if (!pen) return
    ground(pen, art, rows, look, from * CELL)
    pen.fillStyle = 'rgba(255,255,255,.13)'
    for (let x = 1; x < COLS; x++) pen.fillRect(x * CELL, 0, 1, HIGH)
    for (let y = 1; y < VIEW; y++) pen.fillRect(0, y * CELL, WIDE, 1)
    pen.lineWidth = 2
    pen.strokeStyle = '#f33'
    for (const i of lineOf(rows).bad) if (i >= from && i < from + VIEW) pen.strokeRect(1, HIGH - (i - from + 1) * CELL + 1, WIDE - 2, CELL - 2)
    pen.strokeStyle = '#fff'
    if (keys) pen.strokeRect(at[0] * CELL + 1, HIGH - (row - from + 1) * CELL + 1, CELL - 2, CELL - 2)
  })
  const where = (e: PointerEvent<HTMLCanvasElement>): [number, number] => {
    const box = e.currentTarget.getBoundingClientRect()
    return [Math.floor((e.clientX - box.left) / box.width * COLS), from + VIEW - 1 - Math.floor((e.clientY - box.top) / box.height * VIEW)]
  }
  const draw = (way: [number, number][]) => change(way.reduce((now, [x, y]) => withPen(now, x, y, letter, size), rows))
  const key = (e: KeyboardEvent) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1], PageUp: [0, VIEW], PageDown: [0, -VIEW] }[e.key]
    if (step) {
      const y = Math.max(0, Math.min(n - 1, row + step[1]))
      setAt([Math.max(0, Math.min(COLS - 1, at[0] + step[0])), y])
      if (y < from + 1) go(y - 1)
      else if (y > from + VIEW - 2) go(y - VIEW + 2)
    } else if (e.key === ' ' || e.key === 'Enter') draw([[at[0], row]])
    else return
    setKeys(true)
    e.preventDefault()
  }
  if (watch) return <Watch art={art} look={look} track={track} done={() => setWatch(false)} />
  const wrong = verdict(track), bad = lineOf(rows).bad, end = bad.length ? null : raced(track)
  return <>
    <div className="gs-road">
      <Overview art={art} look={look} rows={rows} at={from} go={go} />
      <canvas ref={canvas} className="gs-room gs-track" width={WIDE} height={HIGH} tabIndex={0} role="img"
        aria-label={`Rows ${from + 1} to ${from + VIEW} of the track. Arrow keys move, space draws.${keys ? ` Column ${at[0] + 1}, row ${row + 1}: ${CELLS.find(([l]) => l === rows[row][at[0]])?.[1]}.` : ''}`}
        onPointerDown={(e) => { setKeys(false); e.currentTarget.setPointerCapture(e.pointerId); last.current = where(e); draw([last.current]) }}
        onPointerMove={(e) => { if (last.current) { const to = where(e); draw(line(...last.current, ...to)); last.current = to } }}
        onPointerUp={() => { last.current = null }} onPointerCancel={() => { last.current = null }} onKeyDown={key} />
    </div>
    <label className="field gs-part">Rows {from + 1} to {from + VIEW} of {n}. The cars drive up<input type="range" min={0} max={n - VIEW} value={from} onChange={(e) => go(Number(e.target.value))} /></label>
    <p role="status" className={wrong ? 'gs-warn' : 'muted'}>{wrong || `Can be raced. The studio’s own driver comes in ${placeName(end!.place)} of ${track.rivals + 1} in ${clock(end!.steps)}.${end!.dry ? ` It runs out of fuel at row ${end!.dry}.` : ''}`}{!track.tank && rows.some((r) => r.includes('f')) && ' The fuel on this road does nothing until the car needs fuel.'}{bad.length > 0 && !(bad[0] >= from && bad[0] < from + VIEW) && <> <button type="button" className="btn btn-sm" onClick={() => go(bad[0] - VIEW / 2)}>Go there</button></>}</p>
    <div className="gs-blocks" role="group" aria-label="Draw with">
      {CELLS.map(([l, label]) => <button key={l} type="button" className={l === letter ? 'on' : ''} aria-pressed={l === letter} onClick={() => setLetter(l)}><Cell art={art} look={look} letter={l} />{label}</button>)}
    </div>
    <div className="row-actions" role="group" aria-label="Pen">
      {[1, 3, 5].map((s) => <button key={s} type="button" className={`btn btn-sm ${s === size ? 'btn-primary' : ''}`} aria-pressed={s === size} onClick={() => setSize(s)}>{s === 1 ? 'Thin pen' : s === 3 ? 'Wide pen' : 'Widest pen'}</button>)}
      <button type="button" className="btn btn-sm" disabled={!past.length} onClick={() => { put({ rows: past[past.length - 1] }); setPast(past.slice(0, -1)) }}>Undo last step</button>
      <button type="button" className="btn btn-sm" disabled={bad.length > 0} onClick={() => setWatch(true)}>Watch a race</button>
    </div>
    <div className="row-actions" role="group" aria-label="The whole track">
      <button type="button" className="btn btn-sm" disabled={n >= MOST} onClick={() => change(resized(rows, from + VIEW / 2, 10))}>10 rows more here</button>
      <button type="button" className="btn btn-sm" disabled={n <= FEWEST} onClick={() => change(resized(rows, from + VIEW / 2, -10))}>10 rows fewer here</button>
      <button type="button" className="btn btn-sm" onClick={() => change(mirrored(rows))}>Mirror</button>
      <button type="button" className="btn btn-sm btn-ghost" onClick={() => change(plainTrack(n))}>Plain road</button>
    </div>
  </>
}

/** Tracks of a racing game, drawn cell by cell. The page races on each one while it is drawn. */
export function TrackEditor({ art, look: game, ...props }: LevelEditorProps<Track> & { art: Drawings | null; look: string }) {
  return (
    <Levels {...props} word="Track" max={MAX_TRACKS} time={() => 0} mark={() => ''} fresh={(t) => t}>
      {(track, n, put, tracks) => {
        const look = lookOf(track, n, game), all = tracks.reduce((sum, t) => sum + t.rows.length, 0)
        return <>
          <p className="muted small">The road has to be three cells wide all the way around. After the last row comes the first again. Trees, houses and water stop a car, and beside the road it is slow.</p>
          <div className="gs-form" key={n}>
            <label className="field">Name<input value={track.name} maxLength={24} onChange={(e) => put({ name: e.target.value })} /></label>
            <label className="field">Look<select value={track.look} onChange={(e) => put({ look: e.target.value })}>{LOOKS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></label>
            <Num label="Laps" min={1} max={MAX_LAPS} value={track.laps} set={(laps) => put({ laps })} />
            <Num label="Rivals" min={1} max={MAX_RIVALS} value={track.rivals} set={(rivals) => put({ rivals, goal: Math.min(track.goal, rivals) })} />
            <Num label="How fast the rivals are (1 to 9)" min={1} max={9} value={track.pace} set={(pace) => put({ pace })} />
            <label className="field">Needed for the next track<select value={track.goal} onChange={(e) => put({ goal: Number(e.target.value) })}>{Array.from({ length: track.rivals }, (_, i) => <option key={i} value={i + 1}>{i === 0 ? '1st place' : `${placeName(i + 1)} place or better`}</option>)}</select></label>
            <label className="gs-check"><input type="checkbox" checked={!!track.tank} onChange={(e) => put({ tank: e.target.checked ? 80 : 0 })} />The car needs fuel</label>
            {!!track.tank && <Num label={`Rows a full tank lasts (${FEWEST_TANK} to ${MOST_TANK})`} min={FEWEST_TANK} max={MOST_TANK} value={track.tank} set={(tank) => put({ tank })} />}
          </div>
          {all > MOST_TOGETHER && <p role="alert">All tracks together have {all} rows. {MOST_TOGETHER} fit on the C64: make some shorter.</p>}
          {art?.tiles ? <TrackDrawing key={`${props.version} ${n}`} art={art} look={look} track={track} put={put} /> : <p className="muted">Loading…</p>}
        </>
      }}
    </Levels>
  )
}
