import type { Sound } from './games'

const SOUNDS: Record<Sound, [OscillatorType, number, number, number]> = {
  good: ['square', 660, 990, 0.09], bad: ['sawtooth', 220, 55, 0.4], tick: ['triangle', 440, 330, 0.04], low: ['square', 110, 90, 0.08],
  one: ['square', 330, 330, 0.24], two: ['square', 262, 262, 0.24], three: ['square', 392, 392, 0.24], four: ['square', 196, 196, 0.24],
}
let ctx: AudioContext | null = null
/** A short sound for something that happened in a game. */
export function beep(sound: Sound): void {
  try {
    ctx ??= new AudioContext()
    if (ctx.state === 'suspended') void ctx.resume()
    const [type, from, to, long] = SOUNDS[sound], osc = ctx.createOscillator(), gain = ctx.createGain(), t = ctx.currentTime
    osc.type = type
    osc.frequency.setValueAtTime(from, t)
    osc.frequency.linearRampToValueAtTime(to, t + long)
    gain.gain.setValueAtTime(0.06, t)
    gain.gain.linearRampToValueAtTime(0, t + long)
    osc.connect(gain).connect(ctx.destination)
    osc.start(t)
    osc.stop(t + long)
  } catch { /* no sound on this device */ }
}
