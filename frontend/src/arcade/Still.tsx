import { useEffect, useRef } from 'react'
import { H, NO_PAD, W } from './games'
import type { Game } from './games'
import type { Medal } from './medals'
import './arcade.css'

/** A still of a game for its button, a little way in. */
export function Still({ game }: { game: Game }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    let n = 7
    const w = game.make(() => { n = (n * 16807) % 2147483647; return n / 2147483647 })
    for (let i = 0; i < 260 && !w.over; i++) w.step({ ...NO_PAD, hit: i === 0 || i === 61, fire: ['comets', 'skyline', 'landing'].includes(game.id) && i % 40 < 20 })
    const g = canvas.current?.getContext('2d')
    if (g) void document.fonts.load('8px unscii8').finally(() => w.draw(g))
  }, [game])
  return <canvas ref={canvas} width={W} height={H} aria-hidden />
}

export const MedalSign = ({ medal }: { medal: Medal }) => <i className={`medal medal-${medal}`} role="img" aria-label={`${medal[0].toUpperCase()}${medal.slice(1)} medal`} title={`${medal[0].toUpperCase()}${medal.slice(1)} medal`} />
