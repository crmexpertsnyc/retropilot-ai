import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useLive } from '../hooks/useLive'
import { api } from '../services/api'
import { Card } from './common'

const KEY = 'c64.starter.hidden'
const hidden = () => { try { return localStorage.getItem(KEY) === '1' } catch { return false } }

/** The first steps, on Home until they are done or put away. What is done is looked up, never asked. */
export function GettingStarted({ played }: { played: boolean }) {
  const { status } = useLive()
  const [off, setOff] = useState(hidden)
  const [got, setGot] = useState<{ games: number; password: boolean; saves: number } | null>(null)
  useEffect(() => {
    if (off) return
    Promise.all([api.stats(), api.authStatus(), api.saves()])
      .then(([s, a, v]) => setGot({ games: s.games, password: a.enabled, saves: v.saves.length })).catch(() => {})
  }, [off])
  if (off || !got || !status) return null
  const steps = [
    { done: !!status.configured && !status.simulated, to: '/setup', label: 'Connect your C64 Ultimate', text: 'RetroPilot looks for it on your network. You can do this later and play in the browser first.' },
    { done: got.games > 0, to: '/on-this-pc', label: 'Add your games', text: 'It finds the folders with C64 games on this computer. Your files are only read.' },
    { done: played || got.saves > 0, to: '/library', label: 'Play one', text: 'Pick a game in the library and press Play.' },
    { done: got.password, to: '/settings#password', label: 'Set a password', text: 'So only you can use RetroPilot from other devices on your network.' },
  ]
  const left = steps.filter((s) => !s.done).length
  if (!left) return null
  const next = steps.find((s) => !s.done)
  const close = () => { setOff(true); try { localStorage.setItem(KEY, '1') } catch { /* private window */ } }
  return (
    <Card title="Getting started" className="starter" actions={<button className="btn btn-ghost btn-sm" onClick={close}>Hide this</button>}>
      <ol>{steps.map((s) => (
        <li key={s.to} className={s.done ? 'done' : ''}>
          <span className="starter-box" aria-hidden>{s.done ? '✓' : ''}</span>
          <span><Link to={s.to}>{s.label}</Link>{s.done ? <span className="sr-only"> (done)</span> : s === next && <span className="muted small starter-text">{s.text}</span>}</span>
        </li>))}</ol>
    </Card>
  )
}
