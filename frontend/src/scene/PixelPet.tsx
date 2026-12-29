import { useEffect, useRef } from 'react'
import { useLook } from '../services/look'
import { PETS, PET_W, drawPet, petAt } from './pet'

const W = 72, H = 22
/** Lives above the settings in the menu. It wants nothing; a click makes it jump. */
export function PixelPet() {
  const canvas = useRef<HTMLCanvasElement>(null)
  const stroked = useRef(-1e9)
  const draw = useRef(() => {})
  const { pet, motion } = useLook()
  useEffect(() => {
    const g = canvas.current?.getContext('2d')
    if (!g || pet === 'off') return
    const still = motion === 'less' || window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const show = () => {
      const s = performance.now() / 1000, since = s - stroked.current, hour = new Date().getHours()
      const at = petAt(still ? 20 : s, W - PET_W, hour, since)
      drawPet(g, pet, W, H, still ? { ...at, up: 0 } : at, still ? 0 : s)
    }
    draw.current = show
    show()
    const t = window.setInterval(() => { if (!document.hidden) show() }, still ? 1000 : 100)
    return () => window.clearInterval(t)
  }, [pet, motion])
  if (pet === 'off') return null
  const name = PETS.find(([id]) => id === pet)?.[1].toLowerCase()
  return <button className="pet" onClick={() => { stroked.current = performance.now() / 1000; draw.current() }} aria-label={`Stroke the ${name}`} title="Your pet. Change or remove it in Settings, Look.">
    <canvas ref={canvas} width={W} height={H} aria-hidden /></button>
}
