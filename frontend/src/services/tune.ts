/** A tune of a game, played by the browser. It gives an idea: the real sound is made by the C64's sound chip in the game. */
export interface Tune { lead: number[]; bass: number[]; step: number }

/** When each note begins and ends, in seconds. A note rings until the next one, but at most four steps. */
export function notes(list: number[], step: number): { hz: number; from: number; to: number }[] {
  const at = list.flatMap((hz, i) => hz ? [i] : [])
  return at.map((i, n) => ({ hz: list[i], from: i * step, to: Math.min(at[n + 1] ?? list.length, i + 4) * step }))
}

let stop: (() => void) | null = null
export function stopTune() { stop?.(); stop = null }

export function playTune(tune: Tune, done: () => void) {
  stopTune()
  const ctx = new AudioContext()
  const voice = (list: number[], type: OscillatorType, loud: number) => {
    for (const n of notes(list, tune.step)) {
      const osc = ctx.createOscillator(), gain = ctx.createGain()
      osc.type = type
      osc.frequency.value = n.hz
      const from = ctx.currentTime + 0.05 + n.from, to = ctx.currentTime + 0.05 + n.to
      gain.gain.setValueAtTime(loud, from)
      gain.gain.linearRampToValueAtTime(0, to)
      osc.connect(gain).connect(ctx.destination)
      osc.start(from)
      osc.stop(to)
    }
  }
  voice(tune.lead, 'square', 0.08)
  voice(tune.bass, 'sawtooth', 0.06)
  const end = window.setTimeout(() => { stopTune(); done() }, tune.lead.length * tune.step * 1000 + 300)
  stop = () => { window.clearTimeout(end); void ctx.close() }
}
