// Runs the program of a web page as its own player does, without a browser, and prints what the game reports for each picture.
// Usage: node web_machine.cjs PAGE JOB, a job being {joystick: [bits for each picture], poke: {picture: [[address, value]]}}
const fs = require('fs')
const [page, job] = [fs.readFileSync(process.argv[2], 'utf8'), JSON.parse(fs.readFileSync(process.argv[3], 'utf8'))]
const part = (id) => new RegExp(`<script id="${id}"[^>]*>([\\s\\S]*?)</script>`).exec(page)[1]
const game = JSON.parse(part('game')), C64 = new Function(part('core') + ';return C64')()
const bytes = (s) => Uint8Array.from(Buffer.from(s, 'base64')), files = {}
for (const k in game.files) files[k] = [...bytes(game.files[k])]
const m = C64(bytes(game.prg), { read: (n) => files[n], remove: (n) => { delete files[n] }, write: (n, d) => { files[n] = d } }, 44100)
while (!m.report()) m.frame()
let loud = 0
const seen = job.joystick.map((j, i) => {
  for (const [at, v] of (job.poke || {})[i] || []) m.ram[at] = v
  m.joystick(game.port, j); m.frame()
  for (let k = 0; k < m.sounds; k++) loud = Math.max(loud, Math.abs(m.sound[k]))
  m.sounds = 0
  const r = m.report()
  return [r.state, r.level, r.lives, r.score]
})
console.log(JSON.stringify({ seen, files, dead: m.dead, loud, colors: new Set(m.picture).size }))
