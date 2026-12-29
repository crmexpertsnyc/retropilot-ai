/** Screen savers: like the openings, each picture is a function of time. Nothing flashes, and nothing stays in one place. */
import { C, noise } from '../opening/draw.ts'
import { drawScene, skyAt } from './scene.ts'
import type { Area } from './scene.ts'

export type SaverId = 'stars' | 'bounce' | 'tracks' | 'landscape' | 'clock'
export const SAVERS: [SaverId, string][] = [['stars', 'Stars'], ['bounce', 'Bouncing name'], ['tracks', 'Circuit board'], ['landscape', 'Landscapes'], ['clock', 'Clock']]
type Pen = CanvasRenderingContext2D
export interface SaverFrame { g: Pen; W: number; H: number; /** seconds */ s: number; name: string; now: Date }

/** To and fro between 0 and `most`. */
export const bounce = (v: number, most: number) => { if (most <= 0) return 0; const m = ((v % (2 * most)) + 2 * most) % (2 * most); return m < most ? m : 2 * most - m }
const write = (g: Pen, text: string, x: number, y: number, color: string, size: number) => { g.font = `${size}px unscii8, monospace`; g.textBaseline = 'top'; g.fillStyle = color; g.fillText(text, Math.round(x), Math.round(y)) }

function stars({ g, W, H, s }: SaverFrame) {
  for (let i = 0; i < 160; i++) {
    const turn = noise(i) + s * (0.04 + noise(i + 900) * 0.05), round = Math.floor(turn), z = 1 - (turn - round), key = i * 7 + round * 31
    const x = W / 2 + ((noise(key) - 0.5) * W * 0.5) / z, y = H / 2 + ((noise(key + 3) - 0.5) * H * 0.5) / z, size = z < 0.25 ? 3 : z < 0.55 ? 2 : 1
    g.fillStyle = C[z < 0.3 ? 1 : z < 0.55 ? 15 : z < 0.8 ? 12 : 11]
    g.fillRect(Math.round(x), Math.round(y), size, size)
  }
}
function name({ g, W, H, s, name: text }: SaverFrame) {
  const size = 8 * Math.max(1, Math.min(3, Math.floor(W / (8 * text.length * 1.6)))), wide = text.length * size, x = bounce(s * 23 + 40, W - wide), y = bounce(s * 17 + 25, H - size - 9)
  const hits = Math.floor((s * 23 + 40) / Math.max(1, W - wide)) + Math.floor((s * 17 + 25) / Math.max(1, H - size - 9))
  const color = [3, 7, 13, 10, 14, 15][hits % 6]
  write(g, text, x, y, C[color], size)
  ;[2, 8, 7, 5].forEach((c, i) => { g.fillStyle = C[c]; g.fillRect(Math.round(x), Math.round(y) + size + 1 + i * 2, wide, 2) })
}
function tracks({ g, W, H, s }: SaverFrame) {
  const long = 50, board = Math.floor(s / long), t = s % long, cols = Math.floor(W / 6), rows = Math.floor(H / 6)
  for (let i = 0; i < 36; i++) {
    const seed = board * 97 + i * 13, begin = noise(seed) * 25, steps = Math.min(70, Math.floor((t - begin) * 7))
    if (steps < 1) continue
    let x = Math.floor(noise(seed + 1) * cols), y = Math.floor(noise(seed + 2) * rows), dir = Math.floor(noise(seed + 3) * 4)
    const color = C[[5, 13, 7, 3, 14, 10][i % 6]]
    const dot = (size: number, c: string) => { g.fillStyle = c; g.fillRect(x * 6 + 3 - (size >> 1), y * 6 + 3 - (size >> 1), size, size) }
    dot(5, color); dot(1, C[0])
    for (let k = 0; k < steps; k++) {
      if (noise(seed + 10 + k) > 0.82) dir = (dir + (noise(seed + 200 + k) > 0.5 ? 1 : 3)) % 4
      const dx = [1, 0, -1, 0][dir], dy = [0, 1, 0, -1][dir]
      if (x + dx < 0 || x + dx >= cols || y + dy < 0 || y + dy >= rows) { dir = (dir + 1) % 4; continue }
      g.fillStyle = color
      g.fillRect(x * 6 + 3 + Math.min(0, dx * 6), y * 6 + 3 + Math.min(0, dy * 6), Math.abs(dx) * 6 + 1, Math.abs(dy) * 6 + 1)
      x += dx; y += dy
    }
    dot(3, steps < 70 ? C[1] : color)
  }
}
function landscape(f: SaverFrame) {
  const { g, W, H, s, now } = f, area = (['home', 'play', 'discover', 'c64', 'hobby'] as Area[])[Math.floor(s / 40) % 5]
  const high = Math.min(H, 100), top = Math.round(bounce(s * 1.5, Math.max(0, H - high)))
  g.save(); g.translate(0, top); g.beginPath(); g.rect(0, 0, W, high); g.clip()
  drawScene(g, area, W, high, s, skyAt(now.getHours()))
  g.restore()
}
/** The time. It moves to another place every minute. */
function clock({ g, W, H, now }: SaverFrame) {
  const text = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }), size = 8 * Math.max(2, Math.min(6, Math.floor(W / (8 * text.length * 1.8))))
  const minute = Math.floor(now.getTime() / 60000), x = noise(minute) * (W - text.length * size), y = noise(minute + 5) * (H - size - 14)
  write(g, text, x, y, C[14], size)
  write(g, now.toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'long' }).toUpperCase(), Math.min(x, Math.max(0, W - 220)), y + size + 6, C[12], 8)
}

export function drawSaver(id: SaverId, f: SaverFrame) {
  f.g.fillStyle = C[0]; f.g.fillRect(0, 0, f.W, f.H)
  ;({ stars, bounce: name, tracks, landscape, clock })[id](f)
}
/** Is it time? Never while something plays, a dialog is open or another page inside this one has the keyboard. */
export const saverDue = (minutes: number, idleMs: number, held: boolean) => minutes > 0 && !held && idleMs >= minutes * 60000
