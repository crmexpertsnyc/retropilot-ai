import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { CELLS, COLS, LOOKS, MAX_BOARDS, ROWS, lookOf, mistake, plainBoard, positionOf, rowsOf, search, summary, turn, verdict, withCell } from '../services/puzzlePlan'
import type { Board, Found } from '../services/puzzlePlan'
import { line } from '../services/sprites'
import type { Drawings } from '../services/sprites'
import { Levels } from './LevelEditor'
import type { LevelEditorProps } from './LevelEditor'

const TILE: Record<string, string> = { i: 'ice', T: 'plate', O: 'hole', x: 'crack', G: 'gate', E: 'exit', '^': 'up', v: 'down', '<': 'left', '>': 'right', o: 'gem', '*': 'icegem', B: 'crate', b: 'crate', X: 'crate', '@': 'pad', W: 'enemyup', w: 'enemydown', M: 'enemyleft', m: 'enemyright' }

/** Draws one cell, 16 by 16 dots, as the game shows it. */
function cell(pen: CanvasRenderingContext2D, art: Drawings, look: string, rows: string[], x: number, y: number) {
  const { one, two, own } = art.looks![look], letter = rows[y][x], all = rows.join('')
  pen.fillStyle = art.palette[0]
  pen.fillRect(x * 16, y * 16, 16, 16)
  if (letter === ' ') return
  let name = TILE[letter] ?? `floor_${look}`
  if (letter === '#') name = `wall_${look}_${rows[y + 1]?.[x] === '#' ? 'top' : 'front'}`
  if (letter === 'G' && !all.includes('T')) name = 'gateopen'
  if (letter === 'E' && !/[To*]/.test(all)) name = 'exitopen'
  const color = letter === '#' ? own[0] : letter === 'X' ? art.things!.plate : art.things![name] ?? 0
  art.tiles![name].forEach((r, i) => [...r].forEach((dot, j) => {
    if (dot === '.') return
    pen.fillStyle = art.palette[dot === '1' ? one : dot === '2' ? two : color]
    pen.fillRect(x * 16 + j * 2, y * 16 + i, 2, 1)
  }))
}

function player(pen: CanvasRenderingContext2D, art: Drawings, x: number, y: number) {
  const pic = art.pictures.find((p) => p.id === 'down0')!, color = (id: string) => art.palette[art.colors.find((c) => c.id === id)!.color]
  pic.rows.forEach((r, i) => [...r].forEach((dot, j) => {
    if (dot === '.') return
    pen.fillStyle = color(dot === '1' ? art.shared[0] : dot === '3' ? art.shared[1] : pic.color)
    pen.fillRect(x * 16 - 4 + j * 2, y * 16 - 5 + i, 2, 1)
  }))
}

function Cell({ art, look, letter }: { art: Drawings; look: string; letter: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const pen = ref.current?.getContext('2d')
    if (!pen) return
    pen.setTransform(1, 0, 0, 1, 0, 0)
    pen.fillStyle = art.palette[0]
    pen.fillRect(0, 0, 24, 24)
    pen.setTransform(1, 0, 0, 1, 4, 5)
    cell(pen, art, look, [letter === 'G' || letter === 'E' ? `${letter}T` : letter], 0, 0)
    if (letter === 'P') player(pen, art, 0, 0)
  })
  return <canvas ref={ref} width={24} height={24} aria-hidden="true" />
}

/** The fewest moves for a board, looked for a little at a time so the page never stands still. null: still looking. */
function useWay(rows: string[]): Found | null {
  const [now, setNow] = useState<{ rows: string[]; found: Found } | null>(null)
  useEffect(() => {
    const s = search(rows)
    let timer = window.setTimeout(function more() {
      const until = performance.now() + 12
      let found = null
      while (!found && performance.now() < until) found = s.go(100)
      if (found) setNow({ rows, found })
      else timer = window.setTimeout(more, 0)
    }, 150)
    return () => window.clearTimeout(timer)
  }, [rows])
  return now?.rows === rows ? now.found : null
}

function Drawing({ art, look, rows, letter, put, shown }: { art: Drawings; look: string; rows: string[]; letter: string; put: (change: (rows: string[]) => string[]) => void; shown: { rows: string[]; at: number } | null }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const last = useRef<[number, number] | null>(null)
  const [at, setAt] = useState<[number, number]>([1, 1])
  const [keys, setKeys] = useState(false)
  useEffect(() => {
    const pen = canvas.current?.getContext('2d')
    if (!pen) return
    const now = shown?.rows ?? rows, place = shown?.at ?? rows.join('').indexOf('P')
    for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) cell(pen, art, look, now, x, y)
    player(pen, art, place % COLS, Math.floor(place / COLS))
    if (shown) return
    pen.fillStyle = 'rgba(255,255,255,.13)'
    for (let x = 1; x < COLS; x++) pen.fillRect(x * 16, 0, 1, ROWS * 16)
    for (let y = 1; y < ROWS; y++) pen.fillRect(0, y * 16, COLS * 16, 1)
    if (keys) { pen.strokeStyle = '#fff'; pen.lineWidth = 2; pen.strokeRect(at[0] * 16 + 1, at[1] * 16 + 1, 14, 14) }
  })
  const where = (e: PointerEvent<HTMLCanvasElement>): [number, number] => {
    const box = e.currentTarget.getBoundingClientRect()
    return [Math.floor((e.clientX - box.left) / box.width * COLS), Math.floor((e.clientY - box.top) / box.height * ROWS)]
  }
  const draw = (way: [number, number][]) => put((r) => way.reduce((now, [x, y]) => withCell(now, x, y, letter), r))
  const key = (e: KeyboardEvent) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]
    if (step) setAt(([x, y]) => [Math.max(0, Math.min(COLS - 1, x + step[0])), Math.max(0, Math.min(ROWS - 1, y + step[1]))])
    else if (e.key === ' ' || e.key === 'Enter') draw([at])
    else return
    setKeys(true)
    e.preventDefault()
  }
  return <canvas ref={canvas} className="gs-room" width={COLS * 16} height={ROWS * 16} tabIndex={0} role="img"
    aria-label={`The board, ${COLS} by ${ROWS} cells. Arrow keys move, space draws.${keys ? ` Column ${at[0] + 1}, row ${at[1] + 1}: ${CELLS.find(([l]) => l === rows[at[1]][at[0]])?.[1]}.` : ''}`}
    onPointerDown={(e) => { setKeys(false); e.currentTarget.setPointerCapture(e.pointerId); last.current = where(e); draw([last.current]) }}
    onPointerMove={(e) => { if (last.current) { const to = where(e); draw(line(...last.current, ...to)); last.current = to } }}
    onPointerUp={() => { last.current = null }} onPointerCancel={() => { last.current = null }} onKeyDown={key} />
}

function BoardDrawing({ art, look, board, put }: { art: Drawings; look: string; board: Board; put: (values: Partial<Board>) => void }) {
  const [letter, setLetter] = useState('#')
  const [past, setPast] = useState<string[][]>([])
  const [step, setStep] = useState<{ rows: string[]; n: number } | null>(null)
  const { rows } = board, found = useWay(rows), moves = found?.moves, wrong = found && verdict(found)
  const n = step?.rows === rows ? step.n : null
  const change = (next: string[]) => { setStep(null); if (next !== rows) { setPast((p) => [...p.slice(-99), rows]); put({ rows: next }) } }
  useEffect(() => {
    if (n === null || !moves || n >= moves.length) return
    const t = window.setTimeout(() => setStep({ rows, n: n + 1 }), 450)
    return () => window.clearTimeout(t)
  }, [n, moves, rows])
  const there = n !== null && moves ? moves.slice(0, n).reduce((p, way) => turn(p, way) ?? p, positionOf(rows)) : null
  return <>
    <Drawing art={art} look={look} rows={rows} letter={letter} put={(f) => change(f(rows))} shown={there && { rows: rowsOf(there), at: there.at }} />
    <p role="status" className={wrong ? 'gs-warn' : 'muted'}>{!found ? 'Looking for the way out…' : wrong || (found.sure ? `Can be solved in ${moves!.length} moves.` : `Can be solved. The goal is ${moves!.length} moves; the shortest way was too long to look for.`)}{n !== null && moves && ` Move ${n} of ${moves.length}.`}</p>
    <div className="gs-blocks" role="group" aria-label="Draw with">
      {CELLS.map(([l, label]) => <button key={l} type="button" className={l === letter ? 'on' : ''} aria-pressed={l === letter} onClick={() => setLetter(l)}><Cell art={art} look={look} letter={l} />{label}</button>)}
    </div>
    <div className="row-actions">
      <button type="button" className="btn btn-sm" disabled={!past.length} onClick={() => { setStep(null); put({ rows: past[past.length - 1] }); setPast(past.slice(0, -1)) }}>Undo last step</button>
      <button type="button" className="btn btn-sm" disabled={!moves || !!wrong} onClick={() => setStep(n === null ? { rows, n: 0 } : null)}>{n === null ? 'Show me the way out' : 'Back to drawing'}</button>
      <button type="button" className="btn btn-sm btn-ghost" onClick={() => change(plainBoard())}>Empty the board</button>
    </div>
  </>
}

/** Boards of a puzzle game, drawn cell by cell. The page solves each one while it is drawn. */
export function PuzzleEditor({ art, look: game, ...props }: LevelEditorProps<Board> & { art: Drawings | null; look: string }) {
  return (
    <Levels {...props} word="Board" max={MAX_BOARDS} time={() => 0} mark={() => ''} fresh={(b) => b} wrong={mistake}>
      {(board, n, put) => {
        const look = lookOf(board, n, game)
        return <>
          <p className="muted small">{summary(board)}. The way out opens when every gem is found and every plate has a crate. Crates can be pushed, never pulled, and only one at a time. Enemies go one cell over floor after each move.</p>
          <div className="gs-form" key={n}>
            <label className="field">Name<input value={board.name} maxLength={24} onChange={(e) => put({ name: e.target.value })} /></label>
            <label className="field">Look<select value={board.look} onChange={(e) => put({ look: e.target.value })}>{LOOKS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></label>
            <label className="field">Line below the board<input value={board.hint} maxLength={38} onChange={(e) => put({ hint: e.target.value })} /></label>
          </div>
          {art?.tiles ? <BoardDrawing key={`${props.version} ${n}`} art={art} look={look} board={board} put={put} /> : <p className="muted">Loading…</p>}
        </>
      }}
    </Levels>
  )
}
