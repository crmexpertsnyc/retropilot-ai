/**
 * The openings: short films in C64 colours that play while RetroPilot loads. Each one is a function of time, so the
 * same code gives the film and the still in Settings. All drawn here: no picture files, nothing taken from a game.
 */
export type OpeningId = 'boot' | 'demo' | 'harbor' | 'tape' | 'disk' | 'tv' | 'flight' | 'level'
export const OPENINGS: { id: OpeningId; name: string; text: string }[] = [
  { id: 'boot', name: 'Start screen', text: 'Someone types LOAD and RUN' },
  { id: 'demo', name: 'Scene demo', text: 'Colour bars, stars and a scroller' },
  { id: 'harbor', name: 'Night harbor', text: 'A ferry passes the skyline' },
  { id: 'tape', name: 'Tape loader', text: 'Stripes, and a picture line by line' },
  { id: 'disk', name: 'Disk drive', text: 'The red light and the directory' },
  { id: 'tv', name: 'Old TV', text: 'The tube warms up' },
  { id: 'flight', name: 'Fly-by', text: 'A ship writes the name' },
  { id: 'level', name: 'Level one', text: 'A runner wakes the letters' },
]

type Pen = CanvasRenderingContext2D
export interface Frame { g: Pen; W: number; H: number; /** 0 to 1 */ p: number; /** seconds */ s: number; name: string; greeting: string }

export const C = ['#000000', '#ffffff', '#9f4e44', '#6abfc6', '#a057a3', '#5cab5e', '#50459b', '#c9d487', '#a1683c', '#6d5412', '#cb7e75', '#626262', '#898989', '#9ae29b', '#887ecb', '#adadad']
/** Our runner, 10 by 12: two steps of a run. The digits are colours. */
export const RUN = [
  ['...9999...', '..999999..', '..9aaaa...', '..aa0a0...', '...aaaa...', '..77777...', '.a7777.a..', '..7777....', '..6666....', '..66.66...', '.11...11..', '..........'],
  ['...9999...', '..999999..', '..9aaaa...', '..aa0a0...', '...aaaa...', '..77777...', '..77a77...', '..7777....', '..6666....', '...666....', '...611....', '...11.....'],
]
const clamp = (v: number) => Math.max(0, Math.min(1, v))
/** The same "random" number for the same place, so a film is the same each time. */
export const noise = (n: number) => { const x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x) }

/** How wide the picture is for a window: 272 lines like a C64 with its border, more on a tall phone. */
export function pictureSize(w: number, h: number): { W: number; H: number } {
  const W = Math.max(240, Math.min(640, Math.round((272 * w) / Math.max(1, h))))
  return { W, H: Math.round((W * h) / Math.max(1, w)) }
}
/** The largest letters, in steps of 8 dots, with which a text fits. */
export const letterSize = (text: string, W: number, most = 4) => 8 * Math.max(1, Math.min(most, Math.floor((W - 16) / (8 * Math.max(1, text.length)))))

function write(g: Pen, text: string, x: number, y: number, color: string, size = 8) {
  g.font = `${size}px unscii8, monospace`
  g.textBaseline = 'top'
  g.fillStyle = color
  g.fillText(text, Math.round(x), Math.round(y))
}
const middle = (f: Frame, text: string, y: number, color: string, size = 8) => write(f.g, text, (f.W - text.length * size) / 2, y, color, size)
function fill(f: Frame, color: string) { f.g.fillStyle = color; f.g.fillRect(0, 0, f.W, f.H) }
function title(f: Frame, y: number, color: string, shade: string) {
  const size = letterSize(f.name, f.W)
  middle({ ...f, W: f.W + 4 }, f.name, y + 2, shade, size)
  middle(f, f.name, y, color, size)
  return size
}
function stars(f: Frame, speed: number, count = 70, below = f.H) {
  for (let i = 0; i < count; i++) {
    const far = 1 + (i % 3)
    const x = ((noise(i) * f.W - f.s * speed * far) % f.W + f.W) % f.W
    f.g.fillStyle = [C[11], C[12], C[1]][i % 3]
    f.g.fillRect(Math.floor(x), Math.floor(noise(i + 500) * below), far === 3 ? 2 : 1, 1)
  }
}

function boot(f: Frame) {
  const { g, W, H, p } = f
  fill(f, C[14])
  const w = Math.min(W - 24, 320), h = Math.min(H - 40, 200), x = Math.floor((W - w) / 2), y = Math.floor((H - h) / 2)
  g.fillStyle = C[6]
  g.fillRect(x, y, w, h)
  const load = 'LOAD"GAMES",8,1', typed = (text: string, from: number, to: number) => text.slice(0, Math.round(clamp((p - from) / (to - from)) * text.length))
  const lines: [number, string][] = [[0, ''], [0, `  ** ${f.name} **`], [0, ''], [0, '64K RAM  38911 BYTES FREE'], [0, ''], [0, 'READY.'], [0.08, typed(load, 0.08, 0.34)], [0.4, 'SEARCHING FOR GAMES'],
    [0.47, 'LOADING'], [0.62, 'READY.'], [0.66, typed('RUN', 0.66, 0.74)], [0.8, ''], [0.8, f.greeting]]
  const seen = lines.filter(([at]) => p >= at)
  seen.forEach(([, text], i) => write(g, text.slice(0, Math.floor(w / 8)), x, y + 8 + i * 8, i === 12 ? C[1] : C[14]))
  const last = seen[seen.length - 1][1]
  if (f.s % 0.7 < 0.4) { g.fillStyle = C[14]; g.fillRect(x + last.length * 8, y + 8 + (seen.length - 1) * 8, 8, 8) }
}

function demo(f: Frame) {
  const { g, W, H, s } = f
  fill(f, C[0])
  stars(f, 14)
  const ramps = [[9, 2, 8, 10, 7, 1, 7, 10, 8, 2, 9], [6, 4, 14, 3, 13, 1, 13, 3, 14, 4, 6], [11, 5, 13, 7, 1, 7, 13, 5, 11]]
  ramps.forEach((ramp, b) => {
    const y = H * 0.36 + Math.sin(s * 1.9 + b * 1.3) * H * 0.2
    ramp.forEach((c, i) => { g.fillStyle = C[c]; g.fillRect(0, Math.round(y + i * 2), W, 2) })
  })
  const size = letterSize(f.name, W), left = (W - f.name.length * size) / 2
  ;[...f.name].forEach((ch, i) => {
    const y = H * 0.38 + Math.sin(s * 3 + i * 0.55) * 14
    write(g, ch, left + i * size + 2, y + 2, C[0], size)
    write(g, ch, left + i * size, y, C[1], size)
  })
  const text = `${f.greeting}   ...   ALL YOUR C64 GAMES IN ONE PLACE   ...   PLAY THEM, WATCH THEM, MAKE YOUR OWN   ...`
  g.fillStyle = C[6]
  g.fillRect(0, H - 40, W, 24)
  write(g, text, W - s * 95, H - 36, C[7], 16)
}

function harbor(f: Frame) {
  const { g, W, H, p, s } = f
  const sea = Math.round(H * 0.7)
  fill(f, C[6])
  g.fillStyle = C[0]
  g.fillRect(0, 0, W, Math.round(H * 0.38))
  for (let i = 0; i < 6; i++) g.fillRect(0, Math.round(H * 0.38) + i * 6, W, 5 - i)
  stars(f, 0, 50, H * 0.4)
  g.fillStyle = C[7]
  g.beginPath(); g.arc(W * 0.9, H * 0.3, 13, 0, 7); g.fill()
  g.fillStyle = C[0]
  g.beginPath(); g.arc(W * 0.9 + 6, H * 0.3 - 3, 11, 0, 7); g.fill()
  for (let x = 0, i = 0; x < W; i++) {
    const w = 14 + Math.floor(noise(i + 40) * 20), h = 20 + Math.floor(noise(i + 90) * H * 0.28)
    g.fillStyle = i % 2 ? C[11] : C[0]
    g.fillRect(x, sea - h, w, h)
    if (h > H * 0.24) g.fillRect(x + (w >> 1), sea - h - 12, 1, 12)
    for (let wy = sea - h + 4; wy < sea - 4; wy += 6) for (let wx = x + 3; wx < x + w - 3; wx += 5) if (noise(wx * 3 + wy * 7) > 0.45 + 0.25 * Number(noise(wx + wy + Math.floor(s * 1.5)) > 0.97)) { g.fillStyle = C[7]; g.fillRect(wx, wy, 2, 2) }
    x += w + 1
  }
  g.fillStyle = C[6]
  g.fillRect(0, sea, W, H - sea)
  for (let i = 0; i < 60; i++) {
    const y = sea + 4 + Math.floor(noise(i + 7) * (H - sea - 6)), x = (noise(i + 300) * W + s * (6 + (y - sea) / 4)) % W
    g.fillStyle = i % 4 ? C[14] : C[7]
    g.fillRect(Math.floor(x), y, 6, 1)
  }
  const bx = Math.round(-120 + (W + 60) * clamp(p * 1.05)), by = sea + 14 + Math.round(Math.sin(s * 2.2))
  const part = (c: number, x: number, y: number, w: number, h: number) => { g.fillStyle = C[c]; g.fillRect(bx + x, by + y, w, h) }
  part(8, 0, 0, 104, 12); part(9, 4, 12, 96, 4); part(8, 10, -10, 84, 9); part(8, 24, -19, 56, 8); part(7, 34, -28, 12, 9); part(7, 60, -28, 12, 9); part(1, 0, -1, 104, 1)
  for (let i = 0; i < 10; i++) { part(7, 14 + i * 8, -7, 4, 4); if (i < 6) part(7, 29 + i * 8, -16, 4, 3) }
  title(f, H * 0.09, C[1], C[4])
  if (p > 0.35) middle(f, f.greeting, H * 0.09 + letterSize(f.name, W) + 8, C[3])
}

function tape(f: Frame) {
  const { g, W, H, p, s } = f
  // The stripes slide instead of flickering like the real ones: fast flashes over a whole screen can make people ill.
  for (let y = -((s * 45) % 480), i = 0; y < H; i++) {
    const n = i % 80, h = 6
    g.fillStyle = C[p > 0.9 ? 14 : [6, 7, 2, 3, 0, 5, 4, 8][Math.floor(noise(n * 3) * 8)]]
    g.fillRect(0, Math.floor(y), W, h)
    y += h
  }
  const w = Math.min(W - 40, 320), h = Math.min(H - 60, 200), x = Math.floor((W - w) / 2), y = Math.floor((H - h) / 2)
  g.save()
  g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x, y)
  const inner: Frame = { ...f, W: w, H: h }
  fill(inner, C[0])
  const lines = Math.floor(clamp(p / 0.72) * (h / 8)) * 8
  g.beginPath(); g.rect(0, 0, w, lines); g.clip()
  for (let i = 0; i < 9; i++) { g.fillStyle = C[[6, 6, 4, 4, 2, 10, 8, 7, 7][i]]; g.fillRect(0, (i * h * 0.6) / 9, w, h / 9 + 1) }
  g.fillStyle = C[7]
  g.beginPath(); g.arc(w / 2, h * 0.6, h * 0.24, Math.PI, 0); g.fill()
  for (let i = 0; i < 4; i++) { g.fillStyle = C[2]; g.fillRect(0, h * 0.43 + i * 9, w, i + 1) }
  g.fillStyle = C[0]
  g.fillRect(0, h * 0.6, w, h)
  g.fillStyle = C[14]
  for (let i = -9; i <= 9; i++) for (let y2 = h * 0.6; y2 < h; y2 += 1) g.fillRect(Math.round(w / 2 + (i * w * 0.05 * (1 + ((y2 - h * 0.6) / h) * 7))), y2, 1, 1)
  for (let i = 0; i < 8; i++) g.fillRect(0, Math.round(h * 0.6 + h * 0.4 * ((i + (s * 1.2) % 1) / 8) ** 2), w, 1)
  title(inner, h * 0.14, C[1], C[0])
  g.restore()
  if (p > 0.74) { const text = f.greeting; g.fillStyle = C[0]; g.fillRect((W - text.length * 8) / 2 - 8, y + h - 24, text.length * 8 + 16, 16); middle(f, text, y + h - 20, C[7]) }
}

function disk(f: Frame) {
  const { g, W, H, p, s } = f
  fill(f, C[0])
  const w = Math.min(W - 24, 260), x = Math.floor((W - w) / 2), y = Math.floor(H * 0.1)
  const box = (c: number, bx: number, by: number, bw: number, bh: number) => { g.fillStyle = C[c]; g.fillRect(x + bx, y + by, bw, bh) }
  box(15, 0, 0, w, 74); box(12, 0, 70, w, 4); box(11, 10, 12, w - 20, 44); box(0, 24, 30, w - 48, 6)
  box(12, w / 2 - 14, 22, 28, 22); box(11, w / 2 - 10, 26, 20, 4)
  const busy = p < 0.82
  box(busy && s % 0.24 < 0.17 ? 2 : 9, 18, 60, 8, 4); box(5, 32, 60, 8, 4)
  write(g, f.name.slice(0, Math.floor((w - 60) / 8)), x + 50, y + 59, C[11])
  const track = busy ? 1 + Math.floor(clamp(p / 0.8) * 34) : 18
  for (let i = 0; i < 35; i++) box(i < track || !busy ? 5 : 11, Math.round((i * w) / 35), 82, Math.max(2, Math.floor(w / 35) - 1), 6)
  write(g, `TRACK ${String(track).padStart(2, '0')}`, x, y + 94, C[12])
  const rows = [`0 "${f.name.padEnd(16).slice(0, 16)}" 64`, '21   "LIBRARY"      PRG', '13   "ARCADE"       PRG', '34   "GAME STUDIO"  PRG', '8    "JUKEBOX"      SID', '588 BLOCKS FREE.', '', f.greeting]
  rows.forEach((row, i) => { if (p > 0.16 + i * 0.085) write(g, row, x, y + 112 + i * 10, i === 0 ? C[14] : i === 7 ? C[7] : C[3]) })
}

function tv(f: Frame) {
  const { g, W, H, p, s } = f
  fill(f, C[0])
  if (p < 0.2) {
    const wide = clamp((p - 0.03) / 0.1) * W, high = p < 0.13 ? 2 : 2 + clamp((p - 0.13) / 0.07) * H
    g.fillStyle = p > 0.03 ? C[1] : C[12]
    g.fillRect((W - Math.max(3, wide)) / 2, (H - high) / 2, Math.max(3, wide), high)
    return
  }
  if (p < 0.42) {
    const tick = Math.floor(s * 10)
    for (let y = 0; y < H; y += 3) for (let x = 0; x < W; x += 4) { g.fillStyle = C[[0, 11, 12, 15][Math.floor(noise(x * 1.7 + y * 31 + tick * 101) * 4)]]; g.fillRect(x, y, 4, 3) }
    return
  }
  const jump = p < 0.52 ? Math.round((0.52 - p) * 10 * H * noise(Math.floor(s * 12))) : 0
  g.save()
  g.translate(0, jump)
  ;[1, 7, 3, 5, 4, 2, 6].forEach((c, i) => { g.fillStyle = C[c]; g.fillRect(Math.floor((i * W) / 7), 0, Math.ceil(W / 7), H) })
  const size = letterSize(f.name, W), y = Math.round(H / 2 - size)
  g.fillStyle = C[0]
  g.fillRect(0, y - 16, W, size + 48)
  title(f, y, C[1], C[11])
  middle(f, f.greeting, y + size + 10, C[7])
  g.restore()
  g.fillStyle = 'rgba(0,0,0,.28)'
  for (let i = 0; i < H; i += 2) g.fillRect(0, i, W, 1)
}

function flight(f: Frame) {
  const { g, W, H, p, s } = f
  fill(f, C[0])
  stars(f, 40, 90)
  const size = letterSize(f.name, W), left = (W - f.name.length * size) / 2, y = Math.round(H * 0.4)
  const x = -30 + (W + 80) * clamp(p / 0.62)
  ;[...f.name].forEach((ch, i) => { if (left + i * size < x - 14) write(g, ch, left + i * size, y, C[p < 0.7 ? [1, 7, 13, 3, 14][Math.floor(i + s * 8) % 5] : 1], size) })
  const sy = y + size / 2 + Math.sin(s * 4) * 6
  const dot = (c: number, dx: number, dy: number, w: number, h: number) => { g.fillStyle = C[c]; g.fillRect(Math.round(x + dx), Math.round(sy + dy), w, h) }
  dot(15, -8, -3, 18, 6); dot(1, 10, -2, 5, 4); dot(3, 2, -5, 6, 3); dot(12, -10, -8, 5, 6); dot(12, -10, 3, 5, 6); dot(s % 0.12 < 0.06 ? 7 : 8, -18, -2, 9, 4); dot(2, -24, -1, 7, 2)
  if (p > 0.72) middle(f, f.greeting, y + size + 12, C[3])
  g.fillStyle = C[4]
  g.beginPath(); g.arc(W * 0.8, H * 1.05, H * 0.3, 0, 7); g.fill()
  g.fillStyle = C[6]
  for (let i = 0; i < 5; i++) g.fillRect(W * 0.8 - H * 0.22 + i * 6, H * 0.84 + i * 9, H * 0.36 - i * 4, 3)
}

function level(f: Frame) {
  const { g, W, H, p, s } = f
  const box = (c: number, x: number, y: number, w: number, h: number) => { g.fillStyle = C[c]; g.fillRect(Math.round(x), Math.round(y), w, h) }
  const ground = Math.round(H * 0.78), size = letterSize(f.name, W), left = (W - f.name.length * size) / 2, y = Math.round(ground - 34 - size * 1.4)
  ;[6, 6, 4, 2, 10, 8, 7].forEach((c, i) => box(c, 0, Math.floor((i * ground) / 7), W, Math.ceil(ground / 7)))
  stars(f, 0, 40, ground * 0.3)
  for (let i = 0; i < W / 26 + 1; i++) { const h = 18 + Math.floor(noise(i + 5) * H * 0.2); box(0, i * 26 - 6, ground - h, 24, h); for (let wy = ground - h + 4; wy < ground - 3; wy += 6) for (let k = 0; k < 4; k++) if (noise(i * 9 + wy + k * 3) > 0.6) box(7, i * 26 - 2 + k * 5, wy, 2, 2) }
  for (let i = 0; i < W / 16 + 1; i++) { box(9, i * 16, ground, 16, H - ground); box(8, i * 16 + 1, ground + 5, 14, 5); box(8, i * 16 - 7, ground + 13, 14, 5) }
  box(5, 0, ground, W, 4); box(13, 0, ground, W, 1)
  const x = -20 + (W + 50) * clamp(p / 0.66)
  let jump = 0
  ;[...f.name].forEach((ch, i) => {
    const cx = left + i * size, since = (x - cx - size / 2) / size
    if (ch === ' ') return
    const pop = since > 0 && since < 1.4 ? Math.sin((since / 1.4) * Math.PI) * 9 : 0
    if (Math.abs(since) < 0.5) jump = Math.max(jump, Math.cos(since * Math.PI) * 13)
    box(0, cx + 1, y - pop - 3, size - 2, size + 6); box(since > 0 ? 6 : 11, cx + 2, y - pop - 2, size - 4, size + 4)
    if (since > 0) write(g, ch, cx, y - pop, C[1], size); else { box(12, cx + 4, y, 2, 2); box(12, cx + size - 6, y, 2, 2); box(12, cx + 4, y + size - 2, 2, 2); box(12, cx + size - 6, y + size - 2, 2, 2) }
  })
  RUN[jump > 2 ? 0 : Math.floor(s * 9) % 2].forEach((row, r) => [...row].forEach((d, i) => { if (d !== '.') box(parseInt(d, 16), x + i * 2, ground - 22 - jump + r * 2, 2, 2) }))
  if (p > 0.74) { const w = f.greeting.length * 8 + 16; box(0, (W - w) / 2, ground + 14, w, 16); middle(f, f.greeting, ground + 18, C[7]) }
}

const FILMS: Record<OpeningId, (f: Frame) => void> = { boot, demo, harbor, tape, disk, tv, flight, level }
export function drawOpening(id: OpeningId, f: Frame) {
  f.g.imageSmoothingEnabled = false
  FILMS[id](f)
}
