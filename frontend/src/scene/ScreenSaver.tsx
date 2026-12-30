import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { APP_NAME } from '../edition'
import { look } from '../services/look'
import { SAVERS, drawSaver, saverDue } from './saver'
import type { SaverId } from './saver'
import { roomy } from './scene'

const EVENT = 'start-saver'
/** Starts it now, whatever is set (Settings and Search). */
export const startSaver = () => window.dispatchEvent(new Event(EVENT))
const DOT = 4
const busy = () => document.hidden || !!document.querySelector('[data-dialog], .opening, iframe') || [...document.querySelectorAll<HTMLMediaElement>('video, audio')].some((m) => !m.paused)

/** Covers the window when nobody has done anything for a while. Any key, a click or a move of the mouse ends it. */
export function ScreenSaver() {
  const [id, setId] = useState<SaverId | null>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const last = useRef(0)
  const { pathname } = useLocation()
  useEffect(() => {
    const pick = (): SaverId => { const kind = look().saverKind; return kind === 'random' ? SAVERS[Math.floor(Math.random() * SAVERS.length)][0] : kind }
    const alive = () => { last.current = performance.now() }
    const now = () => setId(pick())
    alive()
    const events = ['pointerdown', 'pointermove', 'keydown', 'wheel', 'touchstart', 'scroll'] as const
    for (const e of events) window.addEventListener(e, alive, { capture: true, passive: true })
    window.addEventListener(EVENT, now)
    const t = window.setInterval(() => {
      if (busy()) { alive(); return }
      if (look().ui !== 'legacy' && saverDue(Number(look().saver) || 0, performance.now() - last.current, !roomy(pathname))) setId((was) => was ?? pick())
    }, 5000)
    return () => { for (const e of events) window.removeEventListener(e, alive, { capture: true }); window.removeEventListener(EVENT, now); window.clearInterval(t) }
  }, [pathname])

  useEffect(() => {
    const c = canvas.current, g = c?.getContext('2d')
    if (!id || !c || !g) return
    const still = look().motion === 'less' || window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const begun = performance.now()
    const draw = () => {
      const W = Math.ceil(window.innerWidth / DOT), H = Math.ceil(window.innerHeight / DOT)
      if (c.width !== W || c.height !== H) { c.width = W; c.height = H }
      // Someone who wants less movement gets the clock: it changes once a minute.
      drawSaver(still ? 'clock' : id, { g, W, H, s: (performance.now() - begun) / 1000 + 8, name: APP_NAME.toUpperCase(), now: new Date() })
    }
    const end = () => setId(null)
    const key = (e: KeyboardEvent) => { e.preventDefault(); e.stopPropagation(); end() }
    // A touch ends with its click, so that it does not press what lies underneath.
    const move = (e: PointerEvent) => { if (e.pointerType === 'mouse' && performance.now() - begun > 700 && Math.abs(e.movementX) + Math.abs(e.movementY) > 2) end() }
    void document.fonts.load('8px unscii8').finally(draw)
    const t = window.setInterval(draw, still || id === 'clock' ? 1000 : 1000 / 24)
    window.addEventListener('keydown', key, true)
    window.addEventListener('pointermove', move)
    return () => { window.clearInterval(t); window.removeEventListener('keydown', key, true); window.removeEventListener('pointermove', move) }
  }, [id])
  if (!id) return null
  return <div className="saver" data-saver={id} onClick={() => setId(null)} role="dialog" aria-label="Screen saver. Press any key to go on."><canvas ref={canvas} aria-hidden /></div>
}
