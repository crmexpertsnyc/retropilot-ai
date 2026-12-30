import { useEffect, useState } from 'react'
import { api, errorMessage } from '../services/api'
import type { AccessInfo } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import { ShareWebGame } from '../pages/ShareWebGame'

/** A C64 build as one web page: to play it on a phone in this network, and to put it on a website. */
export function BuildWeb({ game, build, title, approved }: { game: string; build: string; title: string; approved: boolean }) {
  const [open, setOpen] = useState(false), [access, setAccess] = useState<AccessInfo | null>(null), [problem, setProblem] = useState('')
  const path = gameStudio.web(game, build)
  useEffect(() => {
    if (!open || access) return
    let live = true
    api.access().then((a) => live && setAccess(a)).catch((e) => live && setProblem(errorMessage(e)))
    return () => { live = false }
  }, [open, access])
  const base = access && !access.localOnly && access.urls.find((u) => u.primary)?.url, there = base ? new URL(path, base).href : ''
  const page = async () => { const r = await fetch(path); if (!r.ok) throw new Error('The web page could not be made.'); return r.text() }
  return <details onToggle={(e) => { if (e.target === e.currentTarget) setOpen(e.currentTarget.open) }}><summary>Phone and web page</summary>
    <p>The game as one web page, with buttons for touch. It needs no C64, no emulator and no internet. High scores stay in the browser of the player.</p>
    <div className="row-actions"><a className="btn" href={path} target="_blank" rel="noreferrer">Open the web page</a></div>
    {there && <div className="share-main">
      <img className="share-qr" src={`/api/access/qr.svg?url=${encodeURIComponent(there)}`} alt="QR code of the web page" width={180} height={180} />
      <div className="share-text"><p>Point the camera of your phone at the code. The phone has to be in the same Wi-Fi, and this computer has to stay on.</p><code className="mono" style={{ overflowWrap: 'anywhere' }}>{there}</code></div>
    </div>}
    {access && !there && <p className="muted small">Other devices can’t open this app now. See Settings, Phones and password.</p>}
    {problem && <p role="alert">{problem}</p>}
    <ShareWebGame title={title} file={title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'my-game'} page={page}
      wait={approved ? undefined : 'Publishing opens when this build is approved for release (below). Until then you can try the page yourself and download it.'} />
  </details>
}
