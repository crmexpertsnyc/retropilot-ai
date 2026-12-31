import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { GAMES, NO_PAD } from '../arcade/games'
import { C, noise } from '../opening/draw'
import { runner } from './scene'
import type { Area } from './scene'

const W = 160, H = 100
type Paint = (g: CanvasRenderingContext2D) => void
const box = (g: CanvasRenderingContext2D, c: number, x: number, y: number, w: number, h: number) => { g.fillStyle = C[c]; g.fillRect(x, y, w, h) }
const scaled = (paint: Paint): Paint => (g) => { g.save(); g.scale(0.5, 0.5); paint(g); g.restore() }

const shelf: Paint = (g) => {
  box(g, 9, 0, 0, W, H)
  for (let r = 0; r < 3; r++) {
    for (let x = 3, i = 0; x < W - 8; i++) {
      const w = 6 + Math.floor(noise(i + r * 40) * 7), h = 20 + Math.floor(noise(i + r * 40 + 9) * 7), y = 30 + r * 33 - h
      box(g, [2, 6, 5, 4, 8, 14, 3, 7, 10][Math.floor(noise(i * 3 + r * 17) * 9)], x, y, w, h); box(g, 1, x + 1, y + 4, w - 2, 2); box(g, 0, x + w - 1, y, 1, h)
      x += w
    }
    box(g, 8, 0, 30 + r * 33, W, 4); box(g, 0, 0, 34 + r * 33, W, 1)
  }
}
const studio: Paint = (g) => {
  box(g, 14, 0, 0, W, H)
  g.fillStyle = 'rgba(0,0,0,.13)'
  for (let x = 0; x < W; x += 10) g.fillRect(x, 0, 1, H)
  for (let y = 0; y < H; y += 10) g.fillRect(0, y, W, 1)
  const tile = (c: number, d: number, x: number, y: number) => { box(g, c, x * 10, y * 10, 10, 10); box(g, d, x * 10 + 1, y * 10 + 6, 8, 3) }
  for (let x = 0; x < 16; x++) { tile(5, 9, x, 9); if (x > 2 && x < 7) tile(8, 9, x, 6); if (x > 8 && x < 13) tile(8, 9, x, 4) }
  for (const x of [95, 105, 115]) box(g, 7, x - 2, 32, 5, 6)
  runner(g, 41, 48, 0)
  box(g, 1, 130, 40, 10, 1); box(g, 1, 130, 49, 10, 1); box(g, 1, 130, 40, 1, 10); box(g, 1, 139, 40, 1, 10)
  ;[1, 2, 3, 4, 5, 6, 7].forEach((n) => { box(g, 0, 137, 46, 1, n + 2); box(g, 1, 137 + n, 46 + n, 1, 8 - n) })
}
const toys: Paint = (g) => {
  box(g, 0, 0, 0, W, H)
  for (let r = 0; r < 7; r++) for (let i = 0; i < 12; i++) { const on = noise(r * 13 + i * 5 + 2) > 0.74; box(g, on ? [2, 8, 7, 5, 3, 14, 4][r] : 11, 6 + i * 12 + (i >> 2) * 2, 6 + r * 13, 10, 10); if (on) box(g, 1, 7 + i * 12 + (i >> 2) * 2, 7 + r * 13, 8, 1) }
}
const book: Paint = (g) => {
  box(g, 5, 0, 0, W, H)
  box(g, 0, 18, 14, 124, 74); box(g, 1, 20, 14, 59, 70); box(g, 1, 81, 14, 59, 70); box(g, 15, 76, 14, 3, 70); box(g, 15, 81, 14, 3, 70)
  for (let i = 0; i < 9; i++) box(g, i ? 12 : 6, 26, 21 + i * 6, i ? 24 + Math.floor(noise(i) * 20) : 34, i ? 2 : 3)
  for (let i = 0; i < 16; i++) box(g, i, 89 + (i % 4) * 11, 24 + (i >> 2) * 11, 9, 9)
}
const letters = (g: CanvasRenderingContext2D, text: string, x: number, y: number, c: number) => { g.font = '8px unscii8, monospace'; g.textBaseline = 'top'; g.fillStyle = C[c]; g.fillText(text, x, y) }
const screen: Paint = (g) => {
  box(g, 14, 0, 0, W, H); box(g, 6, 10, 10, W - 20, H - 20)
  ;['LOAD"*",8,1', '', 'SEARCHING FOR *', 'LOADING', 'READY.', 'RUN'].forEach((t, i) => letters(g, t, 14, 15 + i * 10, 14))
  box(g, 14, 14, 76, 8, 8)
}
const tunes: Paint = (g) => {
  box(g, 0, 0, 0, W, H)
  for (let i = 0; i < 18; i++) { const n = 2 + Math.floor(noise(i * 3 + 1) * 9); for (let k = 0; k < n; k++) box(g, k > 8 ? 2 : k > 5 ? 7 : 5, 9 + i * 8, 82 - k * 7, 6, 5) }
  box(g, 6, 0, 90, W, 10); letters(g, 'SID 6581', 8, 91, 14)
}
const news: Paint = (g) => {
  box(g, 0, 0, 0, W, H)
  for (let i = 0; i < 70; i++) box(g, [6, 14, 1][i % 3], Math.floor(noise(i) * W), Math.floor(noise(i + 90) * H), 1, 1)
  for (let r = -34; r <= 34; r++) { const w = Math.round(Math.sqrt(34 * 34 - r * r)); box(g, (r + 60) % 9 < 4 ? 13 : 5, 112 - w, 58 + r, w * 2, 1) }
  box(g, 15, 34, 30, 28, 8); box(g, 1, 62, 32, 8, 4); box(g, 3, 48, 26, 9, 4); box(g, 12, 30, 24, 9, 6); box(g, 12, 30, 38, 9, 6); box(g, 8, 20, 32, 14, 4); box(g, 7, 27, 33, 7, 2)
}
const arcade: Paint = scaled((g) => {
  let n = 11
  const w = GAMES[2].make(() => { n = (n * 16807) % 2147483647; return n / 2147483647 })
  for (let i = 0; i < 330; i++) w.step({ ...NO_PAD, fire: i % 40 < 20, left: i % 200 < 60, right: i % 200 > 120 })
  w.draw(g)
})

const TILES: { to: string; name: string; text: string; area: Area; paint: Paint }[] = [
  { to: '/library', name: 'Library', text: 'All your games', area: 'play', paint: shelf },
  { to: '/arcade', name: 'Arcade', text: 'Twelve quick games', area: 'play', paint: arcade },
  { to: '/game-studio', name: 'Game Studio', text: 'Make your own', area: 'hobby', paint: studio },
  { to: '/stream', name: 'C64 Screen', text: 'Watch it live', area: 'c64', paint: screen },
  { to: '/toys', name: 'Toy box', text: 'Tunes and pictures', area: 'hobby', paint: toys },
  { to: '/jukebox', name: 'SID Jukebox', text: 'Music of the C64', area: 'c64', paint: tunes },
  { to: '/news', name: 'What\'s new', text: 'Fresh games and demos', area: 'discover', paint: news },
  { to: '/handbook', name: 'C64 handbook', text: 'Commands and tricks', area: 'discover', paint: book },
]

function Art({ paint }: { paint: Paint }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => { const g = canvas.current?.getContext('2d'); if (g) void document.fonts.load('8px unscii8').finally(() => { g.imageSmoothingEnabled = false; paint(g) }) }, [paint])
  return <canvas ref={canvas} width={W} height={H} aria-hidden />
}
/** The big picture buttons of the front page. */
export function Tiles({ onGo }: { onGo?: () => void }) {
  return (
    <nav className="tiles" aria-label="Places to go">
      <a className="tile tile-big" data-area="play" href="/games/super-crm-brothers/index.html" onClick={onGo}>
        <img src="/intro/ferry.webp" width={960} height={600} alt="" /><span><strong>Super CRM Brothers</strong> Twelve heroes, one city</span></a>
      {TILES.map((t) => <Link key={t.to} className="tile" data-area={t.area} to={t.to} onClick={onGo}><Art paint={t.paint} /><span><strong>{t.name}</strong> {t.text}</span></Link>)}
    </nav>)
}
