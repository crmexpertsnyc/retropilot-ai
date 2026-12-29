/** The tune maker's sheet: 16 steps, three voices and a drum, like the three voices of the SID and its noise. */
export const STEPS = 16
export const NOTES = ['C5', 'A4', 'G4', 'E4', 'D4', 'C4', 'A3', 'G3']
export const DRUMS = ['Hat', 'Snare', 'Kick']
export interface Tune { bpm: number; voice: OscillatorType; notes: boolean[][]; bass: number[]; drums: boolean[][] }

const row = (s: string) => Array.from({ length: STEPS }, (_, i) => (s[i] ?? '.') !== '.')
const sheet = (rows: string[]) => rows.map(row)
export const emptyTune = (): Tune => ({ bpm: 120, voice: 'square', notes: NOTES.map(() => row('')), bass: Array(STEPS).fill(0), drums: DRUMS.map(() => row('')) })
/** Our own, to begin with. Bass: semitones from C2, 0 is silent, 1 is C. */
export const EXAMPLES: { name: string; tune: Tune }[] = [
  { name: 'Morning load', tune: { bpm: 126, voice: 'square', notes: sheet(['....x.......x...', '..x.......x.....', '......x.......x.', 'x.......x.......', '................', '...x.......x....', '................', '................']), bass: [1, 0, 1, 0, 1, 0, 1, 0, 10, 0, 10, 0, 8, 0, 8, 0], drums: sheet(['..x...x...x...x.', '....x.......x...', 'x.......x.......']) } },
  { name: 'Night ferry', tune: { bpm: 84, voice: 'triangle', notes: sheet(['................', '....x...........', '......x.........', '........x.......', '..........x.....', '................', 'x...........x...', '..............x.']), bass: [10, 0, 0, 0, 10, 0, 0, 0, 6, 0, 0, 0, 8, 0, 0, 0], drums: sheet(['x...x...x...x...', '............x...', 'x...............']) } },
  { name: 'Boss at the door', tune: { bpm: 150, voice: 'sawtooth', notes: sheet(['..............x.', 'x..x..x.........', '............x...', '........x..x....', '................', '................', 'x.......x.......', '................']), bass: [10, 10, 0, 10, 10, 0, 10, 10, 6, 6, 0, 6, 8, 8, 8, 8], drums: sheet(['x.x.x.x.x.x.x.x.', '....x.......x.x.', 'x..x..x.x..x..x.']) } },
]
const NAMES: Record<string, number> = { C: 0, D: 2, E: 4, G: 7, A: 9 }
export const hertz = (note: string) => 440 * 2 ** ((NAMES[note[0]] + (Number(note[1]) - 4) * 12 - 9) / 12)
export const bassHertz = (n: number) => 65.406 * 2 ** ((n - 1) / 12)

/** What a browser kept, or null when it is not a tune. */
export function readTune(text: string | null): Tune | null {
  try {
    const t = JSON.parse(text || 'null')
    const grid = (g: unknown, rows: number) => Array.isArray(g) && g.length === rows && g.every((r) => Array.isArray(r) && r.length === STEPS)
    if (!t || !grid(t.notes, NOTES.length) || !grid(t.drums, DRUMS.length) || !Array.isArray(t.bass) || t.bass.length !== STEPS) return null
    return { bpm: Math.max(50, Math.min(220, Number(t.bpm) || 120)), voice: ['square', 'sawtooth', 'triangle'].includes(t.voice) ? t.voice : 'square',
      notes: t.notes.map((r: unknown[]) => r.map(Boolean)), drums: t.drums.map((r: unknown[]) => r.map(Boolean)), bass: t.bass.map((n: unknown) => Math.max(0, Math.min(13, Math.floor(Number(n)) || 0))) }
  } catch { return null }
}

/** Puts the sounds of one step on the clock. Works for the speakers and for a sound file. */
export function playStep(ctx: BaseAudioContext, out: AudioNode, tune: Tune, step: number, at: number, noise: AudioBuffer) {
  const long = 15 / tune.bpm
  const tone = (hz: number, type: OscillatorType, loud: number, hold: number, end = hz) => {
    const osc = ctx.createOscillator(), gain = ctx.createGain()
    osc.type = type
    osc.frequency.setValueAtTime(hz, at)
    if (end !== hz) osc.frequency.exponentialRampToValueAtTime(end, at + hold)
    gain.gain.setValueAtTime(loud, at)
    gain.gain.linearRampToValueAtTime(0, at + hold)
    osc.connect(gain).connect(out)
    osc.start(at); osc.stop(at + hold)
  }
  const hiss = (loud: number, hold: number) => {
    const src = ctx.createBufferSource(), gain = ctx.createGain()
    src.buffer = noise
    gain.gain.setValueAtTime(loud, at)
    gain.gain.linearRampToValueAtTime(0, at + hold)
    src.connect(gain).connect(out)
    src.start(at); src.stop(at + hold)
  }
  tune.notes.forEach((r, i) => { if (r[step]) tone(hertz(NOTES[i]), tune.voice, tune.voice === 'triangle' ? 0.16 : 0.07, long * 1.8) })
  if (tune.bass[step]) tone(bassHertz(tune.bass[step]), 'sawtooth', 0.11, long * 0.95)
  if (tune.drums[0][step]) hiss(0.05, 0.03)
  if (tune.drums[1][step]) hiss(0.16, 0.13)
  if (tune.drums[2][step]) tone(150, 'triangle', 0.45, 0.14, 45)
}
export function noiseOf(ctx: BaseAudioContext): AudioBuffer {
  const buffer = ctx.createBuffer(1, Math.floor(ctx.sampleRate * 0.3), ctx.sampleRate), data = buffer.getChannelData(0)
  for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1
  return buffer
}
/** A mono 16-bit WAV file. */
export function wav(samples: Float32Array, rate: number): Uint8Array<ArrayBuffer> {
  const bytes = new Uint8Array(44 + samples.length * 2), view = new DataView(bytes.buffer)
  const put = (at: number, s: string) => { for (let i = 0; i < s.length; i++) bytes[at + i] = s.charCodeAt(i) }
  put(0, 'RIFF'); view.setUint32(4, 36 + samples.length * 2, true); put(8, 'WAVEfmt '); view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true)
  view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true); put(36, 'data'); view.setUint32(40, samples.length * 2, true)
  samples.forEach((v, i) => view.setInt16(44 + i * 2, Math.round(Math.max(-1, Math.min(1, v)) * 32767), true))
  return bytes
}
