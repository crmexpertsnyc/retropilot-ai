import { useEffect, useState } from 'react'
import { useLive } from '../hooks/useLive'
import { api } from '../services/api'
import { playNotes } from '../services/playTargets'
import type { PlayTargets } from '../services/playTargets'

/** Under the play buttons: why this game can't start in a place right now. Asked again when the C64 comes or goes. */
export function WhereItRuns({ gameId }: { gameId: number }) {
  const { status } = useLive()
  const [found, setFound] = useState<{ id: number; info: PlayTargets } | null>(null)
  const problem = status?.problem ?? ''
  useEffect(() => {
    let gone = false
    api.playTargets(gameId).then((info) => { if (!gone) setFound({ id: gameId, info }) }).catch(() => { if (!gone) setFound(null) })
    return () => { gone = true }
  }, [gameId, problem])
  const notes = playNotes(found?.id === gameId ? found.info : null)
  if (!notes.length) return null
  return <div className="muted small" role="status" style={{ flexBasis: '100%' }}>{notes.map((n) => <div key={n}>{n}</div>)}</div>
}
