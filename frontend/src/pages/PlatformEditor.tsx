import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { BLOCKS, COLS, doors, FOE, LIFTS, LOOKS, MAX_PLATFORM_LEVELS, MAX_ROOMS, MAX_SIGNS, MAX_WIDE, ROWS, lookOf, mistake, movedSigns, plainRoom, summary, tidy, withBlock } from '../services/platformPlan'
import type { PlatformLevel, Quiz, Sign } from '../services/platformPlan'
import { COLOR_NAMES, line } from '../services/sprites'
import type { Drawings } from '../services/sprites'
import { gameStudio } from '../services/gameStudio'
import { cells } from '../services/levelPicture'
import { Levels, Num } from './LevelEditor'
import type { LevelEditorProps } from './LevelEditor'

const THINGS: Record<string, string> = { '^': 'spikes', o: 'coin', K: 'key', E: 'door', S: 'spring', L: 'heart', H: 'ladder' }

/** Draws one block, 16 by 16 dots, as the game shows it. */
function block(pen: CanvasRenderingContext2D, art: Drawings, look: string, room: string[], x: number, y: number) {
  const { one, two, own } = art.looks![look]
  const letter = room[y][x]
  const tile = (name: string, color: number, row = y) => art.tiles![name].forEach((r, i) => [...r].forEach((dot, j) => {
    if (dot === '.') return
    pen.fillStyle = art.palette[dot === '1' ? one : dot === '2' ? two : color]
    pen.fillRect(x * 16 + j * 2, row * 16 + i, 2, 1)
  }))
  if (letter === '#') tile(look + (y > 0 && room[y - 1][x] === '#' ? 1 : 0), own[0])
  else if (letter === '=') tile(`${look}2`, own[2])
  else if (THINGS[letter]) {
    tile(THINGS[letter], art.things![THINGS[letter]])
    if (letter === 'E' && y > 0) tile('doortop', art.things!.doortop, y - 1)
  } else if (letter === 'D') { // an arch with an arrow, as the engine draws it
    pen.fillStyle = art.palette[3]
    const dot = (px: number, py: number, w: number, h: number) => pen.fillRect(x * 16 + px, y * 16 + py, w, h)
    dot(5, 0, 6, 2); dot(3, 2, 2, 2); dot(11, 2, 2, 2); dot(1, 4, 2, 12); dot(13, 4, 2, 12); dot(7, 6, 2, 6); dot(5, 9, 6, 2)
  } else if (letter === 'P' || letter === 'B' || FOE[letter] || LIFTS.includes(letter)) {
    const lift = LIFTS.includes(letter)
    const pic = art.pictures.find((p) => p.id === (lift ? 'lift' : letter === 'B' ? 'boss0' : FOE[letter] ?? 'hero0'))!
    const color = (id: string) => art.palette[art.colors.find((c) => c.id === id)!.color]
    pic.rows.forEach((r, i) => [...r].forEach((dot, j) => {
      if (dot === '.') return
      pen.fillStyle = color(dot === '1' ? art.shared[0] : dot === '3' ? art.shared[1] : pic.color)
      if (lift) pen.fillRect(x * 16 - 16 + j * 4, y * 16 + i, 4, 1)
      else if (letter === 'B') pen.fillRect(x * 16 - 16 + j * 4, y * 16 - 26 + i * 2, 4, 2)
      else pen.fillRect(x * 16 - 4 + j * 2, y * 16 - 5 + i, 2, 1)
    }))
    if (lift) { // the way it goes
      pen.fillStyle = '#fff'
      for (let i = 0; i < 3; i++) for (const side of [-1, 1]) {
        if (letter === 'm') pen.fillRect(x * 16 + 8 + side * (6 - i) - (side < 0 ? 1 : 0), y * 16 + 12 - i, 1, 1 + 2 * i)
        else pen.fillRect(x * 16 + 8 - i, y * 16 + 12 + side * (4 - i), 1 + 2 * i, 1)
      }
    }
  }
}

/** What stands far behind a level that scrolls: it comes again after 32 blocks. */
function skyline(pen: CanvasRenderingContext2D, art: Drawings, look: string, room: string[], n: number) {
  const far = art.skylines?.[look], { one, two } = art.looks![look]
  if (!far) return
  for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
    const what = '#=^oKESLH'.includes(room[y][x]) ? undefined : far.tiles[far.rows[y][(n * COLS + x) % 32]]
    if (what) art.tiles![what[0]].forEach((r, i) => [...r].forEach((dot, j) => {
      if (dot === '.') return
      pen.fillStyle = art.palette[dot === '1' ? one : dot === '2' ? two : what[1]]
      pen.fillRect(x * 16 + j * 2, y * 16 + i, 2, 1)
    }))
  }
}

function writing(pen: CanvasRenderingContext2D, art: Drawings, signs: Sign[]) {
  pen.font = 'bold 9px monospace'
  pen.textAlign = 'center'
  pen.textBaseline = 'top'
  for (const s of signs) {
    const lines = s.text.toUpperCase().split('|').map((x) => x.trim()), wide = Math.ceil(Math.max(...lines.map((x) => x.length)) / 2) * 2
    pen.fillStyle = art.palette[s.color]
    lines.forEach((text, i) => { const first = (wide - text.length) >> 1; [...text].forEach((c, k) => pen.fillText(c, s.col * 16 + (first + k) * 8 + 4, s.row * 16 + i * 8)) })
  }
}

function Block({ art, look, letter }: { art: Drawings; look: string; letter: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const pen = ref.current?.getContext('2d')
    if (!pen) return
    pen.setTransform(1, 0, 0, 1, 0, 0)
    pen.fillStyle = art.palette[art.looks![look].ground]
    pen.fillRect(0, 0, 24, 24)
    pen.setTransform(1, 0, 0, 1, 4, -8)
    block(pen, art, look, ['.', letter], 0, 1)
  })
  return <canvas ref={ref} width={24} height={24} aria-hidden="true" />
}

function Screen({ art, look, rooms, n, letter, put, scroll, signs }: {
  scroll: boolean; signs: Sign[]; art: Drawings; look: string; rooms: string[][]; n: number; letter: string; put: (change: (rooms: string[][]) => string[][]) => void
}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const last = useRef<[number, number] | null>(null)
  const [at, setAt] = useState<[number, number]>([0, 0])
  const [keys, setKeys] = useState(false)
  const room = rooms[n]
  useEffect(() => {
    const pen = canvas.current?.getContext('2d')
    if (!pen) return
    pen.fillStyle = art.palette[art.looks![look].ground]
    pen.fillRect(0, 0, COLS * 16, ROWS * 16)
    if (scroll) { skyline(pen, art, look, room, n); writing(pen, art, signs.filter((s) => s.screen === n + 1)) }
    for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) block(pen, art, look, room, x, y)
    pen.fillStyle = 'rgba(255,255,255,.13)'
    for (let x = 1; x < COLS; x++) pen.fillRect(x * 16, 0, 1, ROWS * 16)
    for (let y = 1; y < ROWS; y++) pen.fillRect(0, y * 16, COLS * 16, 1)
    if (keys) { pen.strokeStyle = '#fff'; pen.lineWidth = 2; pen.strokeRect(at[0] * 16 + 1, at[1] * 16 + 1, 14, 14) }
  })
  const where = (e: PointerEvent<HTMLCanvasElement>): [number, number] => {
    const box = e.currentTarget.getBoundingClientRect()
    return [Math.floor((e.clientX - box.left) / box.width * COLS), Math.floor((e.clientY - box.top) / box.height * ROWS)]
  }
  const draw = (way: [number, number][]) => put((r) => way.reduce((now, [x, y]) => withBlock(now, n, x, y, letter), r))
  const key = (e: KeyboardEvent) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]
    if (step) setAt(([x, y]) => [Math.max(0, Math.min(COLS - 1, x + step[0])), Math.max(0, Math.min(ROWS - 1, y + step[1]))])
    else if (e.key === ' ' || e.key === 'Enter') draw([at])
    else return
    setKeys(true)
    e.preventDefault()
  }
  return <canvas ref={canvas} className="gs-room" width={COLS * 16} height={ROWS * 16} tabIndex={0} role="img"
    aria-label={`Screen ${n + 1}, ${COLS} by ${ROWS} blocks. Arrow keys move, space draws.${keys ? ` Column ${at[0] + 1}, row ${at[1] + 1}: ${BLOCKS.find(([l]) => l === room[at[1]][at[0]])?.[1]}.` : ''}`}
    onPointerDown={(e) => { setKeys(false); e.currentTarget.setPointerCapture(e.pointerId); last.current = where(e); draw([last.current]) }}
    onPointerMove={(e) => { if (last.current) { const to = where(e); draw(line(...last.current, ...to)); last.current = to } }}
    onPointerUp={() => { last.current = null }} onPointerCancel={() => { last.current = null }} onKeyDown={key} />
}

const SIGN_COLORS = [1, 2, 3, 4, 5, 6, 7]
function Signs({ signs, n, put }: { signs: Sign[]; n: number; put: (signs: Sign[]) => void }) {
  const set = (i: number, values: Partial<Sign>) => put(signs.map((s, k) => k === i ? { ...s, ...values } : s))
  return <details>
    <summary>Signs in this screen</summary>
    <p className="muted small">Letters behind the level. A | begins a second line. Blocks and things stand in front of them.</p>
    {signs.map((s, i) => s.screen === n + 1 && <div className="gs-form" key={i}>
      <label className="field">Text<input value={s.text} maxLength={40} onChange={(e) => set(i, { text: e.target.value })} /></label>
      <Num label="Column" value={s.col + 1} min={1} max={COLS} set={(v) => set(i, { col: Math.round(v) - 1 })} />
      <Num label="Row" value={s.row + 1} min={1} max={ROWS} set={(v) => set(i, { row: Math.round(v) - 1 })} />
      <label className="field">Color<select value={s.color} onChange={(e) => set(i, { color: Number(e.target.value) })}>{SIGN_COLORS.map((c) => <option key={c} value={c}>{COLOR_NAMES[c]}</option>)}</select></label>
      <button type="button" className="btn btn-sm btn-ghost" aria-label={`Delete the sign ${s.text}`} onClick={() => put(signs.filter((_, k) => k !== i))}>Delete sign</button>
    </div>)}
    <button type="button" className="btn btn-sm" disabled={signs.length >= MAX_SIGNS} onClick={() => put([...signs, { screen: n + 1, row: 1, col: 5, text: 'YOUR SIGN', color: 7 }])}>Add a sign</button>
  </details>
}

function Rooms({ art, look, level, put, scroll }: { scroll: boolean; art: Drawings; look: string; level: PlatformLevel; put: (values: Partial<PlatformLevel>) => void }) {
  const [at, setAt] = useState(0)
  const [letter, setLetter] = useState('#')
  const [past, setPast] = useState<Pick<PlatformLevel, 'rooms' | 'signs'>[]>([])
  const signs = level.signs ?? [], most = scroll ? MAX_WIDE : MAX_ROOMS
  const rooms = level.rooms, n = Math.min(at, rooms.length - 1)
  const change = (next: string[][], now = signs) => { if (next !== rooms) { setPast((p) => [...p.slice(-99), { rooms, signs }]); put({ rooms: next, signs: now }) } }
  const here = letter === 'D' ? (scroll ? 'Pulling down at a hidden door leads to a secret room with coins. A level has at most two.' : 'Hidden doors only open in a game that scrolls. The choice is above, in the fields of the design.') : letter === 'P' && n > 0 ? 'The start is always in the first screen.' : letter === 'E' && n < rooms.length - 1 ? 'The door is always in the last screen.' : letter === 'B' && n < rooms.length - 1 ? 'The boss is always in the last screen.' : ''
  return <>
    <div className="gs-tabs" role="group" aria-label="Screen">
      {rooms.map((_, i) => <button key={i} type="button" className={`btn btn-sm ${i === n ? 'btn-primary' : ''}`} aria-pressed={i === n} onClick={() => setAt(i)}>Screen {i + 1}</button>)}
    </div>
    <Screen art={art} look={look} rooms={rooms} n={n} letter={letter} scroll={scroll} signs={signs} put={(f) => change(f(rooms))} />
    <div className="gs-blocks" role="group" aria-label="Draw with">
      {BLOCKS.map(([l, label]) => <button key={l} type="button" className={l === letter ? 'on' : ''} aria-pressed={l === letter} onClick={() => setLetter(l)}><Block art={art} look={look} letter={l} />{label}</button>)}
    </div>
    {here && <p className="muted small" role="status">{here}</p>}
    <div className="row-actions">
      <button type="button" className="btn btn-sm" disabled={!past.length} onClick={() => { put(past[past.length - 1]); setPast(past.slice(0, -1)) }}>Undo last step</button>
      <button type="button" className="btn btn-sm" disabled={rooms.length >= most} onClick={() => { change(tidy([...rooms.slice(0, n + 1), plainRoom(), ...rooms.slice(n + 1)]), movedSigns(signs, n, 'add')); setAt(n + 1) }}>Add a screen</button>
      <button type="button" className="btn btn-sm" disabled={rooms.length >= most} onClick={() => { change(tidy([...rooms.slice(0, n + 1), rooms[n], ...rooms.slice(n + 1)]), movedSigns(signs, n, 'copy')); setAt(n + 1) }}>Copy screen</button>
      <button type="button" className="btn btn-sm btn-ghost" disabled={rooms.length === 1} onClick={() => { change(tidy(rooms.filter((_, i) => i !== n)), movedSigns(signs, n, 'delete')); setAt(Math.max(0, n - 1)) }}>Delete screen</button>
    </div>
    {scroll && <Signs signs={signs} n={n} put={(next) => put({ signs: next })} />}
  </>
}

/** What is asked after the level. Text goes into the design when the field is left, so that half a word is never refused. */
function Question({ quiz, put }: { quiz?: Quiz | null; put: (quiz: Quiz | null) => void }) {
  if (!quiz) return <button className="btn btn-sm" onClick={() => put({ ask: ['WHAT DID YOU LEARN?'], answers: ['THIS', 'THAT'], right: 0 })}>Ask a question after this level</button>
  const answer = (i: number, text: string) => { const answers = quiz.answers.map((x, k) => (k === i ? text : x)); if (text.trim()) put({ ...quiz, answers }) }
  return <fieldset className="field"><legend>Question after this level. The right answer at the first try gives 1,000 points</legend>
    <label className="field">Question, up to 2 lines of 38 letters
      <textarea rows={2} defaultValue={quiz.ask.join('\n')} onBlur={(e) => { const ask = e.target.value.split('\n').slice(0, 2).map((s) => s.slice(0, 38)); if (ask[0].trim()) put({ ...quiz, ask }) }} /></label>
    {quiz.answers.map((x, i) => <div className="row-actions" key={`${quiz.answers.length} ${i}`}>
      <label><input type="radio" name="right" checked={quiz.right === i} onChange={() => put({ ...quiz, right: i })} /> Right</label>
      <input aria-label={`Answer ${i + 1}`} size={30} maxLength={28} defaultValue={x} onBlur={(e) => answer(i, e.target.value)} /></div>)}
    <div className="row-actions">
      {quiz.answers.length < 3 ? <button className="btn btn-sm" onClick={() => put({ ...quiz, answers: [...quiz.answers, 'NONE OF THEM'] })}>Add a third answer</button>
        : <button className="btn btn-sm" onClick={() => put({ ...quiz, answers: quiz.answers.slice(0, 2), right: Math.min(quiz.right, 1) })}>Only two answers</button>}
      <button className="btn btn-sm btn-ghost" onClick={() => put(null)}>Remove the question</button></div>
  </fieldset>
}

/** Levels of a platform game, drawn block by block. */
/** The picture after a level, as the C64 shows it, and a file to take another one from. */
function Shown({ picture, palette, put }: { picture: string; palette: string[]; put: (picture: string) => void }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    let here = true
    if (picture) cells(picture).then(({ wide, tall, ground, colors, shapes }) => {
      const pen = canvas.current?.getContext('2d')
      if (!here || !pen) return
      pen.canvas.width = wide * 8
      pen.canvas.height = tall * 8
      pen.fillStyle = palette[ground]
      pen.fillRect(0, 0, wide * 8, tall * 8)
      colors.forEach((c, i) => {
        pen.fillStyle = palette[c]
        for (let d = 0; d < 64; d++) if (shapes[i * 8 + (d >> 3)] >> (7 - d % 8) & 1) pen.fillRect(i % wide * 8 + d % 8, Math.floor(i / wide) * 8 + (d >> 3), 1, 1)
      })
    }).catch(() => here && setError('This picture can\'t be shown here.'))
    return () => { here = false }
  }, [picture, palette])
  const take = async (file: File) => {
    setBusy(true)
    setError('')
    try { put((await gameStudio.levelPicture(file)).picture) } catch (e) { setError(e instanceof Error ? e.message : String(e)) } finally { setBusy(false) }
  }
  return <fieldset className="field"><legend>Picture after this level, like a postcard</legend>
    {picture && <canvas ref={canvas} width={304} height={136} style={{ width: 304, maxWidth: '100%', imageRendering: 'pixelated' }} role="img" aria-label="The picture as the C64 shows it" />}
    <div className="row-actions">
      <label className="btn btn-sm">{busy ? 'Working…' : picture ? 'Take another picture' : 'Add a picture'}
        <input type="file" hidden accept="image/png,image/jpeg,image/gif,image/webp,image/bmp" disabled={busy}
          onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ''; if (file) void take(file) }} /></label>
      {picture && <button className="btn btn-sm" onClick={() => put('')}>Take it out</button>}
    </div>
    <p className="muted small">Use a picture that is yours. The C64 shows it on black, with one color for each 8 by 8 dots, so simple shapes look best. It is never sent to an AI model.</p>
    {error && <p className="error" role="alert">{error}</p>}
  </fieldset>
}

export function PlatformEditor({ art, theme, scroll, ...props }: LevelEditorProps<PlatformLevel> & { art: Drawings | null; theme: string; scroll: boolean }) {
  return (
    <Levels {...props} max={MAX_PLATFORM_LEVELS} time={() => 0} mark={() => ''} fresh={(l) => l} wrong={(l) => mistake(l, scroll)}>
      {(level, n, put) => {
        const look = lookOf(level, n, theme)
        return <>
          <p className="muted small">{level.rooms.length === 1 ? 'One screen' : `${level.rooms.length} screens`} with {summary(level)}. A jump is 2 blocks high and 3 wide; a spring throws you 5 blocks up. Moving platforms are 3 blocks wide and turn at ground, platforms and the edge of the screen; a lift leaves room for you above it.</p>
          <div className="gs-form" key={n}>
            <label className="field">Name<input value={level.name} maxLength={24} onChange={(e) => put({ name: e.target.value })} /></label>
            <label className="field">Look<select value={level.theme} onChange={(e) => put({ theme: e.target.value })}>{LOOKS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></label>
            <Num label="Time in seconds" value={level.time} min={30} max={250} set={(v) => put({ time: Math.round(v) })} />
            <Num label="Enemy speed %" value={level.speed} min={40} max={220} set={(v) => put({ speed: Math.round(v) })} />
            {level.rooms[level.rooms.length - 1].some((r) => r.includes('B')) && <Num label="Hits the boss takes" value={level.boss_hits} min={1} max={6} set={(v) => put({ boss_hits: Math.round(v) })} />}
          </div>
          <label className="field" key={`lesson ${n}`}>What the player learns, shown when the level is done: a heading, then up to 3 lines of 38 letters
            <textarea rows={4} defaultValue={(level.lesson ?? []).join('\n')} onBlur={(e) => { const v = e.target.value.split('\n').slice(0, 4).map((s) => s.slice(0, 38)); put({ lesson: v.some((s) => s.trim()) ? v : [] }) }} /></label>
          {scroll && doors(level) > 0 && <div key={`secrets ${n}`}>{Array.from({ length: doors(level) }, (_, i) => <label className="field" key={i}>
            Behind hidden door {i + 1}, counted from the left: a heading, then up to 3 lines of 36 letters
            <textarea rows={4} defaultValue={(level.secrets?.[i] ?? []).join('\n')} onBlur={(e) => {
              const v = e.target.value.trimEnd().split('\n').slice(0, 4).map((s) => s.slice(0, 36))
              put({ secrets: [0, 1].map((k) => (k === i ? (v.some((s) => s.trim()) ? v : []) : level.secrets?.[k] ?? [])) })
            }} /></label>)}</div>}
          <Question key={`quiz ${n}`} quiz={level.quiz} put={(quiz) => put({ quiz })} />
          {art && <Shown key={`picture ${n}`} picture={level.picture ?? ''} palette={art.palette} put={(picture) => put({ picture })} />}
          {art?.tiles ? <Rooms key={`${props.version} ${n}`} art={art} look={look} level={level} put={put} scroll={scroll} /> : <p className="muted">Loading…</p>}
        </>
      }}
    </Levels>
  )
}
