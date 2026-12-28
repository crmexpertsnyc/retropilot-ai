import { useEffect, useState } from 'react'
import { useToast } from '../components/Toasts'
import { errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import { playTune, stopTune } from '../services/tune'

const MOODS = ['heroic', 'dark', 'tense', 'calm']
const ON_PAGE = 6
/** A game uses the tunes with its number and the two after it, so choices are three apart. */
const seedAt = (n: number) => n * 3 + 1

/** Listen to tunes and take one. A game has two: for its title and while playing. */
export function TunePicker({ mood: mine, seed, busy, choose }: { mood: string; seed: number; busy: boolean; choose: (mood: string, seed: number) => Promise<void> }) {
  const toast = useToast()
  const [mood, setMood] = useState(mine)
  const [page, setPage] = useState(0)
  const [playing, setPlaying] = useState('')
  useEffect(() => stopTune, [])
  const play = async (n: number, part: 'title' | 'game') => {
    const id = `${mood}${n}${part}`
    stopTune()
    if (playing === id) { setPlaying(''); return }
    setPlaying(id)
    try { playTune((await gameStudio.tune(n, mood))[part], () => setPlaying('')) } catch (e) { setPlaying(''); toast(errorMessage(e), 'error') }
  }
  const row = (n: number, name: string) => (
    <li key={n}>
      <span className="gs-grow"><strong>{name}</strong>{mood === mine && n === seed && <span className="muted small"> · in your game</span>}</span>
      {(['title', 'game'] as const).map((part) => {
        const on = playing === `${mood}${n}${part}`
        return <button key={part} type="button" className="btn btn-sm" aria-pressed={on} aria-label={`${on ? 'Stop' : 'Play'} ${name}, ${part === 'title' ? 'title' : 'while playing'}`} onClick={() => void play(n, part)}>{on ? '■ Stop' : part === 'title' ? '▶ Title' : '▶ While playing'}</button>
      })}
      <button type="button" className="btn btn-sm btn-primary" disabled={busy || (mood === mine && n === seed)} onClick={() => void choose(mood, n)}>Use this</button>
    </li>
  )
  const seeds = Array.from({ length: ON_PAGE }, (_, i) => page * ON_PAGE + i)
  return <>
    <p className="muted small">Every tune is original. Your browser plays the notes; the C64 has its own sound, so it will not be quite the same.</p>
    <label className="field">Mood<select value={mood} onChange={(e) => { stopTune(); setPlaying(''); setMood(e.target.value); setPage(0) }}>{MOODS.map((m) => <option key={m}>{m}</option>)}</select></label>
    <ul className="pane-list">
      {mood === mine && !seeds.some((n) => seedAt(n) === seed) && row(seed, 'The tune of your game')}
      {seeds.map((n) => row(seedAt(n), `Tune ${n + 1}`))}
    </ul>
    <div className="row-actions">
      <button type="button" className="btn btn-sm" disabled={!page} onClick={() => setPage(page - 1)}>← Back</button>
      <button type="button" className="btn btn-sm" onClick={() => setPage(page + 1)}>More tunes →</button>
    </div>
  </>
}
