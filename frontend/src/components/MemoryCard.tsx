import { useCallback, useEffect, useState } from 'react'
import { APP_NAME } from '../edition'
import { api, errorMessage } from '../services/api'
import type { MemoryUse } from '../services/api'
import { Card, Stat } from './common'
import { useToast } from './Toasts'

const mb = (n: number | null | undefined) => (n == null ? undefined : `${Math.round(n)} MB`)
/** Only Chrome and Edge tell a page this. */
const pageUse = () => (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize

/** Settings, Memory: what the server on the PC uses, and a button to give back what it no longer needs. */
export function MemoryCard() {
  const toast = useToast()
  const [use, setUse] = useState<MemoryUse | null>(null)
  const [page, setPage] = useState(pageUse)
  const [busy, setBusy] = useState(false)
  const load = useCallback(() => { setPage(pageUse()); return api.memory().then(setUse).catch(() => {}) }, [])
  useEffect(() => {
    void load()
    const t = window.setInterval(() => { if (!document.hidden) void load() }, 5000)
    return () => window.clearInterval(t)
  }, [load])
  const free = async () => {
    setBusy(true)
    try {
      const now = await api.freeMemory()
      setUse(now)
      toast(now.last?.freed ? `${now.last.freed} MB given back` : 'Nothing to give back: it was tidy already', 'ok')
    } catch (e) { toast(errorMessage(e), 'error') } finally { setBusy(false) }
  }
  return (
    <Card title="Memory" actions={<button className="btn btn-sm" disabled={busy} onClick={free}>Free up memory now</button>}>
      <div className="stats">
        <Stat label={`${APP_NAME} on the PC`} value={use ? mb(use.now) ?? 'Not told by this system' : '…'} hint={use?.peak ? `at most ${mb(use.peak)} since it started` : undefined} />
        {page !== undefined && <Stat label="Scripts of this page" value={mb(page / 1048576)} hint="in this browser tab" />}
      </div>
      <p className="small">{APP_NAME} looks after this by itself. Every ten minutes it gives unused memory back, but never while a game is being started or the C64's picture is on.
        Pages load when you open them, and the connection for AI programs loads when a program uses it.</p>
      {use?.last && <p className="muted small">Last tidied {new Date(use.last.at * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        {use.last.by === 'person' ? ' by you' : ' by itself'}{use.last.freed != null && `: ${use.last.freed} MB given back`}.</p>}
      {use?.aiTools && <p className="muted small">An AI program has connected, so that part is loaded now (about 30 MB, until {APP_NAME} restarts).</p>}
      <p className="muted small">The browser emulator is the biggest user of memory, roughly 150 to 250 MB in the browser while a game runs. Leaving the game gives most of it back, closing the tab all of it.</p>
    </Card>
  )
}
