import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { CELLS, LOOKS, MAX_MAZES, MOST_THINGS, SIZE, begin, disguised, look as lookAt, lookOf, plainMaze, ray, solid, walked, withCell } from '../services/mazePlan'
import type { Eye, Inside, Maze } from '../services/mazePlan'
import { line } from '../services/sprites'
import type { Drawings } from '../services/sprites'
import { Levels } from './LevelEditor'
import type { LevelEditorProps } from './LevelEditor'

const DOTS = 24, WIDE = 320, HIGH = 144
type Art = Drawings & { maze: Inside }
/** Pictures of what stands in a maze, the upper half first. */
const PARTS: Record<string, string[]> = {
  g: ['sentry_top', 'sentry_low'], c: ['crawler'], w: ['warden_top', 'warden_low'], K: ['warden_top', 'warden_low'], o: ['gem'], h: ['med'], a: ['ammo'], H: ['heavy'], r: ['key'], b: ['key'],
}
const OWN: Record<string, number> = { b: 14, K: 4 }

/** A thing with its lower middle at a place; `unit` is how high one of its lines is. `shown` says which columns are free. */
function thing(pen: CanvasRenderingContext2D, art: Art, letter: string, x: number, feet: number, unit: number, shown: (x: number) => boolean = () => true) {
  const parts = PARTS[letter].map((id) => art.pictures.find((p) => p.id === id)!), rows = parts.flatMap((p) => p.rows)
  const paint = (id: string) => art.colors.find((c) => c.id === id)!.color
  const colors: Record<string, number> = { 1: paint(art.shared[0]), 2: OWN[letter] ?? paint(parts[0].color), 3: paint(art.shared[1]) }
  rows.forEach((r, i) => [...r].forEach((dot, j) => {
    const left = x + (j - 6) * 2 * unit
    if (dot === '.' || !shown(left + unit)) return
    pen.fillStyle = art.palette[colors[dot]]
    const top = Math.round(feet - (rows.length - i) * unit)
    pen.fillRect(Math.round(left), top, Math.round(left + 2 * unit) - Math.round(left), Math.max(1, Math.round(feet - (rows.length - i - 1) * unit) - top))
  }))
}

/** One cell from above. */
function cell(pen: CanvasRenderingContext2D, art: Art, look: string, letter: string, x: number, y: number) {
  const [, floor, shade] = art.maze.looks[look], a = x * DOTS, b = y * DOTS, wall = solid(letter)
  pen.fillStyle = art.palette[wall ? art.maze.walls[letter === 'S' ? 1 : wall] : floor]
  pen.fillRect(a, b, DOTS, DOTS)
  if (wall) {
    pen.fillStyle = art.palette[shade]
    if ('+RB'.includes(letter)) { pen.fillRect(a + 4, b + 4, DOTS - 8, DOTS - 8); pen.fillStyle = art.palette[art.maze.walls[wall]]; pen.fillRect(a + 10, b + 10, 4, 4) }
    else if (letter === 'S') { pen.fillStyle = art.palette[1]; for (let i = 4; i < DOTS; i += 6) { pen.fillRect(a + i, b + 2, 3, 2); pen.fillRect(a + i, b + DOTS - 4, 3, 2); pen.fillRect(a + 2, b + i, 2, 3); pen.fillRect(a + DOTS - 4, b + i, 2, 3) } }
    else if (letter === 'E') for (let i = 0; i < DOTS; i += 8) pen.fillRect(a + i, b, 4, DOTS)
    else pen.fillRect(a, b + DOTS - 4, DOTS, 4)
  } else if (letter === 'P') {
    pen.fillStyle = art.palette[1]
    pen.beginPath(); pen.moveTo(a + 12, b + 4); pen.lineTo(a + 20, b + 20); pen.lineTo(a + 4, b + 20); pen.fill()
  } else if (PARTS[letter]) thing(pen, art, letter, a + DOTS / 2, b + DOTS - 1, PARTS[letter].length > 1 ? .53 : 1)
}

function Cell({ art, look, letter }: { art: Art; look: string; letter: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => { const pen = ref.current?.getContext('2d'); if (pen) cell(pen, art, look, letter, 0, 0) })
  return <canvas ref={ref} width={DOTS} height={DOTS} aria-hidden="true" />
}

/** What the player sees, with the patterns and colors of the engine. */
function inside(pen: CanvasRenderingContext2D, art: Art, look: string, drawn: string, eye: Eye) {
  const cells = disguised(drawn)
  const { looks, walls, patterns, focus, tall, man } = art.maze, [ceiling, floor, shade] = looks[look], mid = HIGH / 2, far: number[] = []
  pen.fillStyle = art.palette[ceiling]; pen.fillRect(0, 0, WIDE, mid)
  pen.fillStyle = art.palette[floor]; pen.fillRect(0, mid, WIDE, mid)
  for (let c = 0; c < WIDE / 8; c++) {
    const turn = Math.atan((c * 8 + 4 - WIDE / 2) / focus), hit = ray(cells, eye, eye.turn + turn), flat = Math.max(hit.far * Math.cos(turn), .05)
    far.push(flat)
    const half = Math.min(mid, Math.round(tall / 2 / flat)), colors = [ceiling, floor, shade, walls[solid(hit.wall)]]
    const kind = patterns['+RB'.includes(hit.wall) ? 3 : hit.wall === 'E' ? 4 : (hit.side ? 0 : 1) + (half < 14 ? 1 : 0)]
    for (let y = mid - half; y < mid + half; y++) for (let d = 0; d < 4; d++) {
      pen.fillStyle = art.palette[colors[kind[y % 8] >> (6 - 2 * d) & 3]]
      pen.fillRect(c * 8 + d * 2, y, 2, 1)
    }
  }
  const seen = [...cells].flatMap((x, i) => {
    const dx = i % SIZE + .5 - eye.x, dy = Math.floor(i / SIZE) + .5 - eye.y, ahead = dx * Math.cos(eye.turn) + dy * Math.sin(eye.turn)
    return PARTS[x] && ahead > .4 ? [{ x, ahead, side: (dy * Math.cos(eye.turn) - dx * Math.sin(eye.turn)) / ahead * focus }] : []
  })
  for (const { x, ahead, side } of seen.sort((a, b) => b.ahead - a.ahead)) {
    thing(pen, art, x, WIDE / 2 + side, mid + tall / 2 / ahead, man * tall / ahead / 42, (at) => (far[Math.floor(at / 8)] ?? 0) > ahead)
  }
}

/** A walk through the maze as it is drawn: nobody shoots, and every door opens. */
function Walk({ art, look, rows, done }: { art: Art; look: string; rows: string[]; done: () => void }) {
  const canvas = useRef<HTMLCanvasElement>(null), held = useRef(new Set<string>()), eye = useRef(begin(rows))
  const [place, setPlace] = useState(() => `Column ${Math.floor(eye.current.x) + 1}, row ${Math.floor(eye.current.y) + 1}`)
  useEffect(() => {
    const pen = canvas.current?.getContext('2d')
    if (!pen) return
    canvas.current?.focus()
    const cells = rows.join('')
    let last = performance.now(), first = true, frame = requestAnimationFrame(function draw(now) {
      const t = Math.min(.1, (now - last) / 1000), keys = held.current
      last = now
      if (keys.size || first) {
        const turn = (keys.has('ArrowRight') ? 1 : 0) - (keys.has('ArrowLeft') ? 1 : 0), go = (keys.has('ArrowUp') ? 1 : 0) - (keys.has('ArrowDown') ? 1 : 0)
        eye.current = walked(cells, { ...eye.current, turn: eye.current.turn + turn * t * 2.2 }, go * t * 2.5)
        inside(pen, art, look, cells, eye.current)
        setPlace(`Column ${Math.floor(eye.current.x) + 1}, row ${Math.floor(eye.current.y) + 1}`)
        first = false
      }
      frame = requestAnimationFrame(draw)
    })
    return () => cancelAnimationFrame(frame)
  }, [art, look, rows])
  const hold = (key: string, on: boolean) => { if (on) held.current.add(key); else held.current.delete(key) }
  const press = (e: KeyboardEvent, on: boolean) => { if (/^Arrow/.test(e.key)) { hold(e.key, on); e.preventDefault() } }
  return <>
    <canvas ref={canvas} className="gs-room gs-track" width={WIDE} height={HIGH} tabIndex={0} role="img" aria-label={`The maze from inside. Arrow keys walk and turn. ${place}.`}
      onKeyDown={(e) => press(e, true)} onKeyUp={(e) => press(e, false)} onBlur={() => held.current.clear()} />
    <div className="row-actions" role="group" aria-label="Walk">
      {[['ArrowLeft', 'Turn left'], ['ArrowUp', 'Walk'], ['ArrowDown', 'Back'], ['ArrowRight', 'Turn right']].map(([key, label]) => <button key={key} type="button" className="btn btn-sm"
        onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); hold(key, true) }} onPointerUp={() => hold(key, false)} onPointerCancel={() => hold(key, false)}
        onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') { hold(key, true); e.preventDefault() } }} onKeyUp={() => hold(key, false)} onBlur={() => hold(key, false)}>{label}</button>)}
      <button type="button" className="btn btn-sm btn-primary" onClick={done}>Back to drawing</button>
    </div>
    <p className="muted">{place}. Arrow keys walk and turn. Here nobody shoots and every door opens; “Try this maze” starts the real game.</p>
  </>
}

function MazeDrawing({ art, look, maze, put }: { art: Art; look: string; maze: Maze; put: (values: Partial<Maze>) => void }) {
  const { rows } = maze, { wrong, bad, way } = lookAt(rows), cells = rows.join('')
  const [letter, setLetter] = useState('#')
  const [past, setPast] = useState<string[][]>([])
  const [walk, setWalk] = useState(false)
  const [show, setShow] = useState(false)
  const [at, setAt] = useState<[number, number]>([1, 1])
  const [keys, setKeys] = useState(false)
  const canvas = useRef<HTMLCanvasElement>(null), last = useRef<[number, number] | null>(null), noted = useRef(false)
  /** A line drawn without letting go is one step for Undo. */
  const change = (next: string[], stroke = false) => {
    if (next === rows) return
    if (!stroke || !noted.current) setPast((p) => [...p.slice(-99), rows])
    noted.current = stroke
    put({ rows: next })
  }
  useEffect(() => {
    const pen = canvas.current?.getContext('2d')
    if (!pen) return
    rows.forEach((r, y) => [...r].forEach((l, x) => cell(pen, art, look, l, x, y)))
    pen.fillStyle = 'rgba(255,255,255,.13)'
    for (let i = 1; i < SIZE; i++) { pen.fillRect(i * DOTS, 0, 1, SIZE * DOTS); pen.fillRect(0, i * DOTS, SIZE * DOTS, 1) }
    pen.fillStyle = '#fff'
    if (show) for (const i of way) pen.fillRect(i % SIZE * DOTS + 9, Math.floor(i / SIZE) * DOTS + 9, 6, 6)
    pen.lineWidth = 2
    pen.strokeStyle = '#f33'
    for (const i of bad) pen.strokeRect(i % SIZE * DOTS + 1, Math.floor(i / SIZE) * DOTS + 1, DOTS - 2, DOTS - 2)
    pen.strokeStyle = '#fff'
    if (keys) pen.strokeRect(at[0] * DOTS + 1, at[1] * DOTS + 1, DOTS - 2, DOTS - 2)
  })
  if (walk) return <Walk art={art} look={look} rows={rows} done={() => setWalk(false)} />
  const where = (e: PointerEvent<HTMLCanvasElement>): [number, number] => {
    const box = e.currentTarget.getBoundingClientRect()
    return [Math.floor((e.clientX - box.left) / box.width * SIZE), Math.floor((e.clientY - box.top) / box.height * SIZE)]
  }
  const draw = (to: [number, number][], stroke = false) => change(to.reduce((now, [x, y]) => withCell(now, x, y, letter), rows), stroke)
  const key = (e: KeyboardEvent) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]
    if (step) setAt(([x, y]) => [Math.max(0, Math.min(SIZE - 1, x + step[0])), Math.max(0, Math.min(SIZE - 1, y + step[1]))])
    else if (e.key === ' ' || e.key === 'Enter') draw([at])
    else return
    setKeys(true)
    e.preventDefault()
  }
  const many = [...cells].filter((x) => PARTS[x]).length
  return <>
    <canvas ref={canvas} className="gs-room gs-maze" width={SIZE * DOTS} height={SIZE * DOTS} tabIndex={0} role="img"
      aria-label={`The maze from above, ${SIZE} by ${SIZE} cells. Arrow keys move, space draws.${keys ? ` Column ${at[0] + 1}, row ${at[1] + 1}: ${CELLS.find(([l]) => l === rows[at[1]][at[0]])?.[1]}.` : ''}`}
      onPointerDown={(e) => { setKeys(false); e.currentTarget.setPointerCapture(e.pointerId); last.current = where(e); noted.current = false; draw([last.current], true) }}
      onPointerMove={(e) => { if (last.current) { const to = where(e); draw(line(...last.current, ...to), true); last.current = to } }}
      onPointerUp={() => { last.current = null }} onPointerCancel={() => { last.current = null }} onKeyDown={key} />
    <p role="status" className={wrong ? 'gs-warn' : 'muted'}>{wrong || `Can be finished: ${way.length} steps to the way out.`} {many} of {MOST_THINGS} machines and things.</p>
    <div className="gs-blocks" role="group" aria-label="Draw with">
      {CELLS.map(([l, label]) => <button key={l} type="button" className={l === letter ? 'on' : ''} aria-pressed={l === letter} onClick={() => setLetter(l)}><Cell art={art} look={look} letter={l} />{label}</button>)}
    </div>
    <div className="row-actions">
      <button type="button" className="btn btn-sm btn-primary" disabled={cells.split('P').length !== 2} onClick={() => setWalk(true)}>Walk through it</button>
      <button type="button" className="btn btn-sm" aria-pressed={show} disabled={!way.length} onClick={() => setShow(!show)}>{show ? 'Hide the way out' : 'Show the way out'}</button>
      <button type="button" className="btn btn-sm" disabled={!past.length} onClick={() => { put({ rows: past[past.length - 1] }); setPast(past.slice(0, -1)) }}>Undo last step</button>
      <button type="button" className="btn btn-sm btn-ghost" onClick={() => change(plainMaze())}>Empty the maze</button>
    </div>
  </>
}

/** Mazes of a first-person shooter, drawn from above. The page solves each one while it is drawn, and shows it from inside. */
export function MazeEditor({ art, look: game, ...props }: LevelEditorProps<Maze> & { art: Drawings | null; look: string }) {
  return (
    <Levels {...props} word="Maze" max={MAX_MAZES} time={() => 0} mark={() => ''} fresh={(m) => m} wrong={(m) => lookAt(m.rows).wrong}>
      {(maze, n, put) => {
        const look = lookOf(maze, n, game)
        return <>
          <p className="muted small">The outside is always closed. Locked doors need the key of their color somewhere in front of them. A way out stands in place of a wall. A hidden door looks like the wall beside it and opens when somebody walks against it; the way out may not need one. A boss keeps the way out shut until it falls.</p>
          <div className="gs-form" key={n}>
            <label className="field">Name<input value={maze.name} maxLength={24} onChange={(e) => put({ name: e.target.value })} /></label>
            <label className="field">Look<select value={maze.look} onChange={(e) => put({ look: e.target.value })}>{LOOKS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></label>
          </div>
          {art?.maze ? <MazeDrawing key={`${props.version} ${n}`} art={{ ...art, maze: art.maze }} look={look} maze={maze} put={put} /> : <p className="muted">Loading…</p>}
        </>
      }}
    </Levels>
  )
}
