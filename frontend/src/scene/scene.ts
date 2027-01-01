/** Pixel landscapes for the top of the pages: one per part of the menu. Functions of time, like the openings. */
import { C, RUN, noise } from '../opening/draw.ts'

export type Area = 'home' | 'play' | 'c64' | 'discover' | 'hobby'
type Pen = CanvasRenderingContext2D
type Box = (color: number, x: number, y: number, w: number, h: number) => void
const boxes = (g: Pen): Box => (color, x, y, w, h) => { g.fillStyle = C[color]; g.fillRect(Math.round(x), Math.round(y), w, h) }
const wrap = (v: number, m: number) => ((v % m) + m) % m

export function runner(g: Pen, x: number, y: number, step: number) {
  RUN[step % 2].forEach((row, r) => [...row].forEach((d, i) => { if (d !== '.') { g.fillStyle = C[parseInt(d, 16)]; g.fillRect(Math.round(x) + i, Math.round(y) + r, 1, 1) } }))
}

export type Sky = 'day' | 'dusk' | 'night'
export const skyAt = (hour: number): Sky => (hour >= 8 && hour < 17 ? 'day' : (hour >= 6 && hour < 8) || (hour >= 17 && hour < 20) ? 'dusk' : 'night')
export const greetingAt = (hour: number) => (hour < 5 ? 'Still up?' : hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening')

/** Two colours mixed by a pattern of dots, the way machines with sixteen colours did it. */
function fade(box: Box, W: number, y: number, h: number, a: number, b: number) {
  box(a, 0, y, W, h)
  for (let r = 0; r < h; r++) {
    const every = [8, 4, 2, 2][Math.min(3, Math.floor((r / h) * 4))]
    for (let x = (r * 3) % every; x < W; x += every) box(b, x, y + r, r / h > 0.75 ? every - 1 : 1, 1)
  }
}
function twinkle(box: Box, W: number, H: number, s: number, n: number) {
  for (let i = 0; i < n; i++) if (noise(i + Math.floor(s * 2 + i) * 0.01) > 0.12) box([11, 15, 1][i % 3], noise(i) * W, noise(i + 77) * H, 1, 1)
}

function harbor(g: Pen, W: number, H: number, s: number, sky: Sky) {
  const box = boxes(g), sea = Math.round(H * 0.68)
  const colors = { day: [14, 14, 3, 3], dusk: [6, 4, 10, 7], night: [0, 0, 6, 6] }[sky], band = Math.ceil(sea / 3)
  for (let i = 0; i < 3; i++) fade(box, W, i * band, band, colors[i], colors[i + 1])
  if (sky === 'night') twinkle(box, W, sea * 0.6, s, 60)
  const sun = Math.round(W * 0.72)
  g.fillStyle = C[sky === 'night' ? 15 : 7]
  for (let r = -9; r <= 9; r++) { const w = Math.round(Math.sqrt(90 - r * r)); g.fillRect(sun - w, Math.round(H * (sky === 'dusk' ? 0.5 : 0.24)) + r, w * 2, 1) }
  if (sky !== 'night') for (let i = 0; i < 4; i++) { const x = wrap(i * 140 + s * (2 + i), W + 60) - 50, y = 8 + i * 9; box(1, x + 6, y, 18, 3); box(1, x, y + 3, 34, 3); box(15, x + 3, y + 6, 26, 1) }
  const lit = sky !== 'day'
  for (const far of [true, false]) for (let x = far ? -6 : 0, i = 0; x < W; i++) {
    const seed = i + (far ? 200 : 0), w = 11 + Math.floor(noise(seed + 3) * 14), h = Math.round((far ? 0.3 : 0.16) * H + noise(seed + 50) * H * 0.26), wall = far ? (lit ? 6 : 12) : lit ? 0 : 11
    box(wall, x, sea - h, w, h)
    if (h > H * 0.36) { box(wall, x + (w >> 1) - 2, sea - h - 4, 5, 4); box(wall, x + (w >> 1), sea - h - 10, 1, 6) }
    for (let wy = sea - h + 3; wy < sea - 3; wy += 4) for (let wx = x + 2; wx < x + w - 2; wx += 3) { const n = noise(wx * 5 + wy * 3 + seed); if (n > 0.55) box(lit ? (n > 0.9 ? 1 : 7) : far ? 15 : 3, wx, wy, 1, 2) }
    x += w + (far ? 0 : 1 + Math.floor(noise(seed) * 5))
  }
  box(sky === 'day' ? 6 : 6, 0, sea, W, H - sea)
  for (let i = 0; i < W / 5; i++) { const y = sea + 2 + Math.floor(noise(i + 9) * (H - sea - 3)); box(i % 5 ? 14 : lit ? 7 : 3, wrap(noise(i + 31) * W + s * (2 + (y - sea) / 3), W), y, 4, 1) }
  const b = (c: number, x: number, y: number, w: number, h: number) => box(c, wrap(s * 11 + W * 0.3, W + 140) - 80 + x, sea + 1 + Math.sin(s * 1.6) + y, w, h)
  b(8, 0, 2, 66, 8); b(9, 3, 10, 60, 2); b(8, 6, -4, 54, 6); b(8, 16, -9, 34, 5); b(1, 0, 1, 66, 1); b(7, 22, -15, 7, 6); b(7, 37, -15, 7, 6)
  for (let i = 0; i < 8; i++) { b(lit ? 7 : 3, 9 + i * 6, -2, 3, 2); if (i < 5) b(lit ? 7 : 3, 19 + i * 6, -7, 3, 2) }
  for (let i = 0; i < 4; i++) b(15, 24 - i * 5 - wrap(s * 4, 5), -18 - i * 3, 3 + i, 2)
}

function level(g: Pen, W: number, H: number, s: number) {
  const box = boxes(g), ground = H - 7, go = s * 26
  box(14, 0, 0, W, H)
  for (let i = 0; i < W / 60 + 2; i++) { const x = wrap(i * 74 - go * 0.15, W + 90) - 50; box(1, x + 5, 4 + (i % 3) * 3, 16, 2); box(1, x, 6 + (i % 3) * 3, 28, 2) }
  for (let i = 0; i < W / 44 + 3; i++) { const x = wrap(i * 52 - go * 0.4, W + 110) - 70, h = 8 + Math.floor(noise(i) * 10); for (let r = 0; r < h; r += 2) box(i % 2 ? 5 : 13, x + (h - r) , ground - h + r, 24 + r * 2, 2) }
  for (let i = 0; i < Math.ceil(W / 8) + 2; i++) { const x = i * 8 - wrap(go, 8); box(9, x, ground, 8, 7); box(8, x + 1, ground + 3, 6, 3) }
  box(5, 0, ground, W, 2); for (let i = 0; i < W / 4 + 1; i++) box(5, i * 4 - wrap(go, 4), ground + 2, 2, 1)
  const at = W * 0.3, gap = 88
  let up = 0
  for (let i = -1; i < W / gap + 2; i++) {
    const n = i + Math.floor(go / gap), x = n * gap - go + 30, crate = n % 3 !== 2, d = x + 4 - (at + 5)
    if (crate) { box(8, x, ground - 9, 9, 9); box(7, x + 1, ground - 8, 7, 1); box(9, x + 1, ground - 5, 7, 1); box(9, x + 4, ground - 9, 1, 9) }
    if (crate && Math.abs(d) < 22) up = Math.max(up, 15 * (1 - (d / 22) ** 2))
    if (x + 40 > at + 6) for (let k = 0; k < 3; k++) { const dx = x + 34 + k * 9, w = [5, 3, 1, 3][Math.floor(s * 6 + k) % 4]; box(7, dx - (w >> 1), ground - 12, w, 5); if (w > 1) box(1, dx, ground - 11, 1, 3) }
  }
  runner(g, at, ground - 11 - up, up > 1 ? 0 : Math.floor(s * 9))
}

function keys(g: Pen, W: number, H: number, s: number) {
  const box = boxes(g)
  box(0, 0, 0, W, H)
  const ramps = [[6, 14, 3, 1, 3, 14, 6], [9, 2, 10, 7, 10, 2, 9], [11, 5, 13, 1, 13, 5, 11]]
  ramps.forEach((ramp, b) => ramp.forEach((c, i) => box(c, 0, (H - 14) / 2 - 5 + Math.sin(s * 1.5 + b * 2.1) * (H - 18) * 0.42 + i * 1, W, 1)))
  box(9, 0, H - 13, W, 13); box(8, 0, H - 13, W, 1)
  ;[2, 8, 7, 5].forEach((c, i) => box(c, 6, H - 11 + i * 2, 26, 1))
  for (let r = 0; r < 2; r++) for (let i = 0; i < W / 8; i++) {
    const x = 40 + i * 8 + r * 4, down = noise(i * 7 + r * 3 + Math.floor(s * 3) * 1.7) > 0.965
    if (x > W - 10) break
    box(0, x, H - 11 + r * 5, 7, 5); box(down ? 7 : 11, x, H - 11 + r * 5 + (down ? 1 : 0), 6, down ? 3 : 4); if (!down) box(12, x + 1, H - 11 + r * 5, 4, 1)
  }
}

function space(g: Pen, W: number, H: number, s: number) {
  const box = boxes(g)
  box(0, 0, 0, W, H)
  for (let i = 0; i < W / 5; i++) { const f = 1 + (i % 3); box([6, 14, 1][i % 3], wrap(noise(i) * W - s * 4 * f, W), noise(i + 300) * H, f === 3 ? 2 : 1, 1) }
  const disc = (x: number, y: number, r: number, a: number, b: number) => { for (let i = -r; i <= r; i++) { const w = Math.round(Math.sqrt(r * r - i * i)); box((i + 60) % 5 < 2 ? b : a, x - w, y + i, w * 2, 1) } }
  disc(Math.round(W * 0.82), Math.round(H * 0.95), Math.round(H * 0.72), 5, 13)
  const px = Math.round(W * 0.38), pr = Math.round(H * 0.2)
  disc(px, Math.round(H * 0.38), pr, 8, 10); box(7, px - pr * 2, H * 0.38, pr * 4, 1); box(15, px - pr * 1.6, H * 0.38 + 1, pr * 3.2, 1)
  const x = wrap(s * 30, W + 80) - 40, y = H * 0.6 + Math.sin(s * 1.7) * H * 0.16
  box(15, x, y, 14, 4); box(1, x + 14, y + 1, 4, 2); box(3, x + 7, y - 2, 5, 2); box(12, x - 2, y - 3, 5, 3); box(12, x - 2, y + 4, 5, 3); box(Math.floor(s * 14) % 2 ? 7 : 8, x - 7, y + 1, 7, 2)
}

function factory(g: Pen, W: number, H: number, s: number) {
  const box = boxes(g), belt = H - 8, go = s * 12
  box(9, 0, 0, W, H)
  for (let r = 0; r < H / 4; r++) for (let i = 0; i < W / 10 + 1; i++) box(noise(r * 31 + i) > 0.82 ? 8 : 2, i * 10 - (r % 2) * 5, r * 4, 9, 3)
  for (let i = 0; i < W / 90; i++) { box(0, i * 90 + 14, 3, 22, 11); box(3, i * 90 + 15, 4, 9, 9); box(3, i * 90 + 26, 4, 9, 9) }
  box(0, 0, belt - 1, W, 9); box(12, 0, belt, W, 2); for (let i = 0; i < W / 10 + 1; i++) { box(11, i * 10, belt + 3, 7, 4); box(15, i * 10 + [1, 3, 5, 3][Math.floor(s * 6) % 4], belt + 4, 1, 2) }
  const press = Math.round(W * 0.5), beat = wrap(go, 34) / 34, fall = beat > 0.4 && beat < 0.6 ? 6 : 0
  for (let i = 0; i < W / 34 + 2; i++) {
    const x = i * 34 + wrap(go, 34) - 34, done = x > press - 12
    if (done) { const c = [6, 5, 4, 2, 14][wrap(i - Math.floor(go / 34), 5)]; box(0, x, belt - 13, 13, 13); box(c, x + 1, belt - 12, 11, 11); box(1, x + 3, belt - 7, 7, 5); box(15, x + 4, belt - 12, 5, 3) } else { box(0, x, belt - 13, 13, 13); box(11, x + 1, belt - 12, 11, 11) }
  }
  box(0, press - 12, 0, 26, 6); box(15, press - 2, 4, 6, 4 + fall); box(7, press - 9, 7 + fall, 20, 3); box(0, press - 9, 10 + fall, 20, 1)
}

export function drawScene(g: Pen, area: Area, W: number, H: number, s: number, sky: Sky = 'night') {
  if (area === 'home') harbor(g, W, H, s, sky)
  else ({ play: level, c64: keys, discover: space, hobby: factory })[area](g, W, H, s)
}

/** The part of the menu a page belongs to. */
const AREAS: [Area, string[]][] = [
  ['play', ['/library', '/games', '/arcade', '/on-this-pc', '/tidy', '/catalog', '/amiga-games', '/assembly64', '/downloads', '/sync', '/emulate', '/playlists', '/compatibility', '/gallery']],
  ['c64', ['/stream', '/controller', '/jukebox', '/menu', '/stick', '/files', '/devices', '/troubleshooting', '/settings', '/setup']],
  ['discover', ['/news', '/handbook', '/store', '/directory', '/events', '/magazines', '/bbs']],
  ['hobby', ['/studio', '/game-studio', '/toys', '/collection', '/shop', '/repair']],
]
export const areaOf = (path: string): Area => AREAS.find(([, l]) => l.some((p) => path === p || path.startsWith(p + '/')))?.[0] ?? 'home'
/** Pages that need every line of the window for themselves. */
export const roomy = (path: string) => !['/stream', '/emulate/', '/controller', '/menu', '/bbs/'].some((p) => path === p || path.startsWith(p.endsWith('/') ? p : p + '/'))
