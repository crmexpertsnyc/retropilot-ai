import { useEffect, useRef } from 'react'
import { useLook } from '../services/look'
import { drawScene, skyAt } from './scene'
import type { Area } from './scene'

const DOT = 3
/** The landscape at the top of a page. Decoration: twelve pictures a second, none while it is out of sight. */
export function Scenery({ area, lines }: { area: Area; lines: number }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const { scenery, motion } = useLook()
  useEffect(() => {
    const c = canvas.current, g = c?.getContext('2d')
    if (!c || !g) return
    const still = scenery === 'still' || motion === 'less' || window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const begun = performance.now() - 4000
    let seen = true
    const draw = () => {
      const W = Math.max(80, Math.ceil(c.clientWidth / DOT))
      if (c.width !== W) c.width = W
      drawScene(g, area, W, lines, still ? 4 : (performance.now() - begun) / 1000, skyAt(new Date().getHours()))
    }
    draw()
    const size = new ResizeObserver(draw)
    size.observe(c)
    const eye = new IntersectionObserver(([e]) => { seen = e.isIntersecting })
    eye.observe(c)
    const t = still ? 0 : window.setInterval(() => { if (seen && !document.hidden) draw() }, 1000 / 12)
    return () => { window.clearInterval(t); size.disconnect(); eye.disconnect() }
  }, [area, lines, scenery, motion])
  if (scenery === 'off') return null
  return <canvas ref={canvas} className="scenery" height={lines} style={{ height: lines * DOT }} aria-hidden />
}
