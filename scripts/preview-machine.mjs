// The C64 of make_previews.py: runs the player's own machine and answers on the standard output.
// Asked: "f<stick>" one picture, "s" the state of the machine, "p" the picture.
import { readFileSync, writeSync } from 'node:fs'
import { createInterface } from 'node:readline'

const [, , player, program, port, line] = process.argv
const { C64 } = await import(player)
const m = C64(readFileSync(program), null, 0), end = Number(line)
const put = (bytes) => { for (let at = 0; at < bytes.length;) { try { at += writeSync(1, bytes, at) } catch (e) { if (e.code !== 'EAGAIN') throw e } } }
const answer = (x) => { const text = Buffer.from(JSON.stringify(x)), size = Buffer.alloc(4); size.writeUInt32LE(text.length); put(Buffer.concat([size, text])) }
for await (const ask of createInterface({ input: process.stdin })) {
  if (ask[0] === 'f') {
    m.joystick(Number(port), Number(ask.slice(1)))
    m.frame(end)
    if (m.dead) throw new Error(m.dead)
    put(m.ram)
  } else if (ask === 's') {
    const { ram, io, ...rest } = m.save()
    answer(rest); put(ram); put(io)
  } else if (ask === 'p') put(new Uint8Array(m.picture.buffer))
}
