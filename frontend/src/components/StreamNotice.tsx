import { useState } from 'react'
import { api, errorMessage } from '../services/api'
import { reachable } from '../services/streamNotice'
import type { Notice } from '../services/streamNotice'

export type { Notice }

/** In place of the picture: why there is none here, where to look instead, and how to have it on both. */
export function StreamNotice({ notice, onAgain }: { notice: Notice; onAgain: () => void }) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const others = reachable(notice.others, location.hostname)
  const elsewhere = notice.reason === 'taken' || notice.reason === 'port'

  const again = async () => {
    if (!notice.canTake) return onAgain()
    setBusy(true)
    setProblem(null)
    try {
      await api.stream('video', 'start')
    } catch (e) {
      setProblem(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="video-notice" role="status" onClick={(e) => e.stopPropagation()} onDoubleClick={(e) => e.stopPropagation()}
      onKeyDown={(e) => e.stopPropagation()}>
      <p><strong>{elsewhere ? 'The picture is in use elsewhere' : 'No picture'}</strong></p>
      <p>{notice.text}</p>
      {others.length > 0 && <p>Open it there: {others.map((o, i) => (
        <span key={o.url}>{i > 0 && ' · '}<a href={`${o.url}/stream`} target="_blank" rel="noopener noreferrer">{o.name} ({new URL(o.url).host})</a></span>
      ))}</p>}
      {elsewhere && <p className="small">To see it on both, connect the two copies once under <a href="/sync">Library sync</a>.</p>}
      <button className="btn btn-primary" onClick={again} disabled={busy}>
        {notice.reason === 'taken' ? 'Show it here instead' : 'Try again'}</button>
      {problem && <p className="error-text small">{problem}</p>}
    </div>
  )
}
