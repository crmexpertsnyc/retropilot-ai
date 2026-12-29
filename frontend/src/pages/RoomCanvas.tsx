import { useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { FLOOR, HIGH, WIDE } from '../services/adventure'
import type { Look, Place, Room, Step, World } from '../services/adventure'
import { drawPerson, drawPic, roomBlocks } from '../services/roomPicture'
import type { Kit, Pictures } from '../services/roomPicture'
import { line } from '../services/sprites'
import type { Drawings } from '../services/sprites'

export interface Art { kit: Kit; pics: Pictures; palette: string[]; dark: number; skin: number }
export function artOf(d: Drawings, pics: Pictures): Art {
  const color = (id: string) => d.colors.find((c) => c.id === id)!.color
  return { kit: d.kit!, pics, palette: d.palette, dark: color('dark'), skin: color('skin') }
}
export type Grid = 'blocks' | 'floor'
export interface Shows { floor?: boolean; areas?: boolean; stands?: boolean; picked?: string; states?: Record<string, string>; mark?: Place | null }

function paintRoom(pen: CanvasRenderingContext2D, art: Art, w: World, room: Room, s: Shows) {
  pen.fillStyle = '#000'
  pen.fillRect(0, 0, WIDE * 16, HIGH * 16)
  roomBlocks(art.pics, w, room, s.states).forEach((pic, i) => drawPic(pen, pic, i % WIDE * 16, Math.floor(i / WIDE) * 16, room.colors, art.palette))
  if (s.floor) room.floor.forEach((row, y) => [...row].forEach((c, x) => {
    if (c === '.') return
    pen.fillStyle = c === '#' ? 'rgba(80,220,120,.42)' : 'rgba(250,190,60,.5)'
    pen.fillRect(x * 16, y * 8 + 32, 15, 7)
  }))
  const people: [Look, Place][] = w.actors.filter((a) => a.room === room.id && s.states?.[a.id] !== 'gone').map((a) => [a, a.place])
  if (w.room === room.id) people.push([w.hero, w.place])
  people.sort((a, b) => a[1].at[1] - b[1].at[1]).forEach(([who, p]) => drawPerson(pen, art.kit, who, p.at, p.face, 'stand', art.palette, art.dark, art.skin))
  const box = (at: Step, size: Step, on: boolean) => {
    pen.strokeStyle = '#000'; pen.lineWidth = on ? 4 : 3; pen.strokeRect(at[0] * 16 + 1.5, at[1] * 16 + 1.5, size[0] * 16 - 3, size[1] * 16 - 3)
    pen.strokeStyle = on ? '#fff' : '#7fd4ff'; pen.lineWidth = on ? 2 : 1; pen.strokeRect(at[0] * 16 + 1.5, at[1] * 16 + 1.5, size[0] * 16 - 3, size[1] * 16 - 3)
  }
  const spot = (at: Step, on: boolean) => {
    pen.fillStyle = '#000'; pen.fillRect(at[0] * 16 + 3, at[1] * 8 + 32, 10, 8)
    pen.fillStyle = on ? '#fff' : '#7fd4ff'; pen.fillRect(at[0] * 16 + 5, at[1] * 8 + 34, 6, 4)
  }
  const lie = [...room.objects, ...w.items.filter((i) => i.room === room.id).map((i) => ({ ...i, size: [1, 1] as Step }))]
  for (const o of lie) if (s.areas || o.id === s.picked) box(o.at, o.size, o.id === s.picked)
  for (const o of lie) if (o.stand && (s.stands || o.id === s.picked)) spot(o.stand.at, o.id === s.picked)
  for (const a of w.actors) if (a.room === room.id && a.id === s.picked) { pen.strokeStyle = '#fff'; pen.lineWidth = 2; pen.strokeRect(a.place.at[0] * 16 - 3, a.place.at[1] * 8 - 1, 22, 40) }
  if (s.mark) spot(s.mark.at, true)
}

/** A small picture of a room that nobody can click. */
export function RoomThumb({ art, w, room, states }: { art: Art; w: World; room: Room; states?: Record<string, string> }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => { const pen = ref.current?.getContext('2d'); if (pen) paintRoom(pen, art, w, room, { states }) }, [art, w, room, states])
  return <canvas ref={ref} className="ad-thumb" width={WIDE * 16} height={HIGH * 16} aria-hidden="true" />
}

/** The room to draw in: with mouse, finger or keys. ``grid``: whether places are blocks or steps of the floor. ``act`` gets every place on the
 *  way, and whether it is the beginning of a stroke. */
export function RoomCanvas({ art, w, room, shows, grid, label, act, hover }: {
  art: Art; w: World; room: Room; shows: Shows; grid: Grid; label: string; act: (cells: Step[], first: boolean) => void; hover?: (at: Step) => string
}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const last = useRef<Step | null>(null)
  const [at, setAt] = useState<Step>([9, 6])
  const [keys, setKeys] = useState(false)
  const high = grid === 'blocks' ? HIGH : FLOOR, tall = grid === 'blocks' ? 16 : 8, top = grid === 'blocks' ? 0 : 32
  const here: Step = [at[0], Math.min(at[1], high - 1)]
  useEffect(() => {
    const pen = canvas.current?.getContext('2d')
    if (!pen) return
    paintRoom(pen, art, w, room, shows)
    pen.fillStyle = 'rgba(255,255,255,.14)'
    for (let x = 1; x < WIDE; x++) pen.fillRect(x * 16, top, 1, 128 - top)
    for (let y = 1; y < high; y++) pen.fillRect(0, y * tall + top, 320, 1)
    if (keys) { pen.strokeStyle = '#ff5'; pen.lineWidth = 2; pen.strokeRect(here[0] * 16 + 1, here[1] * tall + top + 1, 14, tall - 2) }
  })
  const where = (e: PointerEvent<HTMLCanvasElement>): Step => {
    const box = e.currentTarget.getBoundingClientRect()
    const x = Math.floor((e.clientX - box.left) / box.width * WIDE), y = Math.floor(((e.clientY - box.top) / box.height * 128 - top) / tall)
    return [Math.max(0, Math.min(WIDE - 1, x)), Math.max(0, Math.min(high - 1, y))]
  }
  const key = (e: KeyboardEvent) => {
    const go = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]
    if (go) setAt([Math.max(0, Math.min(WIDE - 1, here[0] + go[0])), Math.max(0, Math.min(high - 1, here[1] + go[1]))])
    else if (e.key === ' ' || e.key === 'Enter') act([here], true)
    else return
    setKeys(true)
    e.preventDefault()
  }
  const what = keys ? `Column ${here[0] + 1}, row ${here[1] + 1}${hover ? `: ${hover(here)}` : ''}` : ''
  return <>
    <canvas ref={canvas} className="gs-room" width={WIDE * 16} height={HIGH * 16} tabIndex={0} role="img" aria-label={`${label} Arrow keys move, space acts.`}
      onPointerDown={(e) => { setKeys(false); e.currentTarget.setPointerCapture(e.pointerId); last.current = where(e); act([last.current], true) }}
      onPointerMove={(e) => { if (!last.current) return; const to = where(e); if (to[0] === last.current[0] && to[1] === last.current[1]) return; const way = line(...last.current, ...to).slice(1); last.current = to; act(way, false) }}
      onPointerUp={() => { last.current = null }} onPointerCancel={() => { last.current = null }} onKeyDown={key} />
    <span className="ad-live" aria-live="polite">{what}</span>
  </>
}

/** Chooses a step of the floor in a small picture of a room. */
export function StepPicker({ art, w, room, value, label, pick }: { art: Art; w: World; room: Room; value: Place | null; label: string; pick: (at: Step) => void }) {
  const [open, setOpen] = useState(false)
  return <div className="field">{label}
    <div className="row-actions"><button type="button" className="btn btn-sm" aria-expanded={open} onClick={() => setOpen(!open)}>{value ? `Column ${value.at[0] + 1}, row ${value.at[1] + 1}` : 'Choose a place'}</button></div>
    {open && <div className="ad-pick"><p className="muted small">Choose a green or yellow step in “{room.name}”.</p>
      <RoomCanvas art={art} w={w} room={room} shows={{ floor: true, mark: value }} grid="floor" label={`${label}: a step on the floor of ${room.name}.`}
        act={([at]) => { if (room.floor[at[1]][at[0]] !== '.') pick(at) }} hover={([x, y]) => room.floor[y][x] === '.' ? 'no floor' : 'floor'} /></div>}
  </div>
}

/** A picture of the kit, as it looks on the floor or wall of this room. */
export function StampPic({ art, id, two, most = 3 }: { art: Art; id: string; two: Step; most?: number }) {
  const ref = useRef<HTMLCanvasElement>(null)
  const s = art.pics.stamps.find((x) => x.id === id)
  useEffect(() => {
    const pen = ref.current?.getContext('2d')
    if (!pen || !s) return
    pen.fillStyle = '#000'
    pen.fillRect(0, 0, 999, 999)
    s.rows.forEach((r, y) => [...r].forEach((l, x) => drawPic(pen, art.pics.blocks[l] ?? art.pics.blocks[' '], x * 16, y * 16, two, art.palette)))
  }, [s, art, two])
  return s ? <canvas ref={ref} width={s.size[0] * 16} height={s.size[1] * 16} style={{ height: `${Math.min(most, s.size[1]) * 1.4}rem`, width: 'auto' }} aria-hidden="true" /> : null
}

/** Somebody from the front, or walking. */
export function PersonPic({ art, who, walks }: { art: Art; who: Look; walks: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null)
  const [tick, setTick] = useState(0)
  useEffect(() => { if (!walks) return; const t = window.setInterval(() => setTick((n) => n + 1), 160); return () => window.clearInterval(t) }, [walks])
  useEffect(() => {
    const pen = ref.current?.getContext('2d')
    if (!pen) return
    pen.setTransform(1, 0, 0, 1, 0, 0)
    pen.fillStyle = '#223'
    pen.fillRect(0, 0, 32, 44)
    pen.setTransform(1, 0, 0, 1, 8, 3)
    drawPerson(pen, art.kit, who, [0, 0], walks ? 'right' : 'front', ['step 1', 'stand', 'step 2', 'stand'][tick % 4], art.palette, art.dark, art.skin)
  })
  return <canvas ref={ref} className="ad-person" width={32} height={44} aria-hidden="true" />
}
