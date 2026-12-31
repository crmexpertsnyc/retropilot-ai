import assert from 'node:assert/strict'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import { EXAMPLES } from '../src/services/gameKinds.ts'
import { PREVIEWS, readDemo, type Machine } from '../src/services/previews.ts'

const files = new URL('../public/previews/', import.meta.url), engines = new URL('../../backend/app/gamestudio/engines/', import.meta.url)
const made = readdirSync(engines, { withFileTypes: true }).filter((d) => d.isDirectory() && existsSync(new URL(`${d.name}/engine.json`, engines)))
  .map((d) => JSON.parse(readFileSync(new URL(`${d.name}/engine.json`, engines), 'utf8')).id as string)

test('every kind of game has a preview, two pictures and a text to begin with', () => {
  assert.deepEqual(Object.keys(PREVIEWS).sort(), made.sort())
  for (const [id, p] of Object.entries(PREVIEWS)) {
    assert.ok(p.does.endsWith('.') && p.features.length >= 3 && p.features.length <= 4 && EXAMPLES[id], id)
    for (const name of [`${id}.png`, `${id}-2.png`]) assert.equal(readFileSync(new URL(name, files)).readUInt32BE(16), 352, name)
  }
})

test('every demo plays 5 to 10 seconds, moves, and is the same each time it begins again', async () => {
  const { C64 } = await import(`data:text/javascript;base64,${readFileSync(new URL('player.js', files)).toString('base64')}`)
  for (const id of made) {
    const demo = readDemo(new Uint8Array(readFileSync(new URL(`${id}.bin`, files)))), m: Machine = C64(new Uint8Array(2), null, 0)
    assert.ok(demo.sticks.length >= 250 && demo.sticks.length <= 500, id)
    const seen = [0, 1].map(() => {
      m.load(demo.moment)
      const sums: number[] = []
      demo.sticks.forEach((s, i) => { m.joystick(demo.port, s); m.frame(demo.end); if (i % 50 === 0) sums.push(m.picture.reduce((a, v, n) => (a + (v & 0xFFFFFF) * (n % 251)) % 1e9, 0)) })
      return sums
    })
    assert.equal(m.dead, ''); assert.deepEqual(seen[0], seen[1], id); assert.ok(new Set(seen[0]).size >= seen[0].length - 2, id)
  }
  assert.throws(() => readDemo(new Uint8Array([123, 125, 10])), /damaged/)
})
