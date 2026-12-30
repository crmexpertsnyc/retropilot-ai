import { useCallback, useEffect, useRef, useState } from 'react'
import { APP_NAME } from '../edition'
import { look } from '../services/look'
import { playTune, stopTune } from '../services/tune'
import { OPENINGS, drawOpening, noise, pictureSize } from './draw'
import type { OpeningId } from './draw'
import { another, shouldOpen } from './when'

export const OPENING_EVENT = 'retropilot-opening'
export const SECONDS = { short: 2.5, normal: 5, long: 9 }
/** Plays one now, whatever is set (the button in Settings). */
export const playOpening = (id: OpeningId | 'random') => window.dispatchEvent(new CustomEvent(OPENING_EVENT, { detail: id }))
export const openingName = () => APP_NAME.toUpperCase().slice(0, 20)
export const greetingOf = (text: string) => (text.trim() || 'PRESS PLAY').toUpperCase().slice(0, 28)

const pick = (id: string): OpeningId => {
  if (id !== 'random') return id as OpeningId
  let last: string | null = null
  try { last = localStorage.getItem('c64.opening.last') } catch { /* private window */ }
  const got = another(OPENINGS.map((o) => o.id), last, Math.random())
  try { localStorage.setItem('c64.opening.last', got) } catch { /* private window */ }
  return got as OpeningId
}
function first(): OpeningId | null {
  const l = look()
  const today = new Date().toDateString()
  try {
    const due = shouldOpen({ opening: l.ui === 'legacy' ? 'off' : l.opening, when: l.openingWhen, path: window.location.pathname, today,
      seenThisVisit: !!sessionStorage.getItem('c64.opening.seen'), lastDay: localStorage.getItem('c64.opening.day') })
    if (!due) return null
    sessionStorage.setItem('c64.opening.seen', '1')
    localStorage.setItem('c64.opening.day', today)
  } catch { return null }
  return pick(l.opening)
}

// Our own few bars, higher or lower for each opening.
const LEAD = [0, 0, 7, 0, 12, 0, 7, 0, 3, 0, 7, 0, 15, 0, 12, 0, 5, 0, 8, 0, 12, 0, 8, 0, 7, 0, 10, 0, 14, 0, 19, 0], BASS = [0, 0, 0, 0, 0, 0, 0, 0, 5, 5, 5, 5, 7, 7, 7, 7]
const tune = (id: OpeningId) => {
  const base = 220 * 2 ** (OPENINGS.findIndex((o) => o.id === id) / 12), hz = (n: number, octave: number) => base * 2 ** (n / 12 + octave)
  return { step: 0.11, lead: [...LEAD, ...LEAD].map((n, i) => (i % 2 ? 0 : hz(n, 1))), bass: [...BASS, ...BASS, ...BASS, ...BASS].map((n) => hz(n, -1)) }
}

/** The film over the whole window. The page loads behind it; any key or tap ends it. */
export function Opening() {
  const [id, setId] = useState<OpeningId | null>(first)
  const [out, setOut] = useState(false)
  const canvas = useRef<HTMLCanvasElement>(null)
  const leaving = useRef(false)
  /** The picture breaks up into blocks and the page stands behind it. */
  const end = useCallback(() => {
    if (leaving.current) return
    leaving.current = true
    setOut(true); stopTune()
    const c = canvas.current, g = c?.getContext('2d'), done = () => { leaving.current = false; setId(null); setOut(false) }
    if (!c || !g || look().motion === 'less' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) { done(); return }
    const size = 16, cols = Math.ceil(c.width / size), rows = Math.ceil(c.height / size)
    const left = Array.from({ length: cols * rows }, (_, i) => i).sort((a, b) => noise(a) + (a % cols) / cols - noise(b) - (b % cols) / cols)
    const all = left.length
    let from = 0
    const step = (now: number) => {
      from ||= now
      const until = all * (1 - Math.min(1, (now - from) / 520))
      while (left.length > until) { const i = left.shift()!; g.clearRect((i % cols) * size, Math.floor(i / cols) * size, size, size) }
      if (left.length) requestAnimationFrame(step); else done()
    }
    requestAnimationFrame(step)
    // A page in the background gets no frames; it must not stay covered.
    window.setTimeout(() => { if (leaving.current) done() }, 1500)
  }, [])
  useEffect(() => {
    const play = (e: Event) => { setOut(false); setId(pick((e as CustomEvent<string>).detail)) }
    window.addEventListener(OPENING_EVENT, play)
    return () => window.removeEventListener(OPENING_EVENT, play)
  }, [])
  useEffect(() => {
    if (!id || !canvas.current) return
    const l = look(), c = canvas.current, g = c.getContext('2d')!
    const still = l.motion === 'less' || window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const long = still ? 1.8 : SECONDS[l.openingLength]
    let begun = 0, frame = 0, over = false
    const draw = (now: number) => {
      if (leaving.current) return
      begun ||= now
      const s = (now - begun) / 1000, { W, H } = pictureSize(window.innerWidth, window.innerHeight)
      if (c.width !== W || c.height !== H) { c.width = W; c.height = H }
      // Someone who wants less movement gets one still picture.
      drawOpening(id, { g, W, H, p: still ? 0.9 : Math.min(1, s / long), s: still ? 3 : s, name: openingName(), greeting: greetingOf(l.greeting) })
      if (s >= long) { if (!over) { over = true; end() } return }
      frame = requestAnimationFrame(draw)
    }
    let gone = false
    // The C64 letters first, or the picture would begin in another font. Half a second at most.
    void Promise.race([document.fonts.load('8px unscii8'), new Promise((r) => window.setTimeout(r, 500))]).then(() => {
      if (gone) return
      if (l.openingSound) try { playTune(tune(id), () => {}) } catch { /* no sound here */ }
      frame = requestAnimationFrame(draw)
    })
    const skip = (e: Event) => { e.preventDefault(); e.stopPropagation(); end() }
    window.addEventListener('keydown', skip, true)
    return () => { gone = true; cancelAnimationFrame(frame); stopTune(); window.removeEventListener('keydown', skip, true) }
  }, [id, end])
  if (!id) return null
  return (
    <div className={`opening ${out ? 'opening-out' : ''}`} onClick={end} role="dialog" aria-label={`${APP_NAME} is starting`}>
      <canvas ref={canvas} aria-hidden />
      <button className="opening-skip" onClick={end}>Skip</button>
    </div>
  )
}

/** One opening as a small picture; it moves while `live`. */
export function OpeningStill({ id, live, greeting }: { id: OpeningId; live: boolean; greeting: string }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const g = canvas.current?.getContext('2d')
    if (!g) return
    const show = (p: number, s: number) => drawOpening(id, { g, W: 320, H: 200, p, s, name: openingName(), greeting: greetingOf(greeting) })
    const quiet = look().motion === 'less' || window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let frame = 0, begun = 0
    const run = (now: number) => { begun ||= now; const s = ((now - begun) / 1000) % 6; show(Math.min(1, s / 5), s); frame = requestAnimationFrame(run) }
    void document.fonts.load('8px unscii8').finally(() => { if (live && !quiet) frame = requestAnimationFrame(run); else show(0.86, 2.3) })
    return () => cancelAnimationFrame(frame)
  }, [id, live, greeting])
  return <canvas ref={canvas} width={320} height={200} aria-hidden />
}
