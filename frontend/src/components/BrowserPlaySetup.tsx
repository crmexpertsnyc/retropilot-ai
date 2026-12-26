import { useEffect, useState } from 'react'
import { BROWSER_PLAY } from '../edition'
import { errorMessage, get, post, request } from '../services/api'
import { Card, formatBytes } from './common'
import { useToast } from './Toasts'

const at = '/api/browser-play'

/** The page behind "Play in browser" in the Windows app until its emulator is there. Reloading then opens the game that was asked for. */
export function BrowserPlaySetup() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [bytes, setBytes] = useState(0)
  useEffect(() => { get<{ bytes: number }>(at).then((s) => setBytes(s.bytes)).catch((e) => setError(errorMessage(e))) }, [])
  const add = async () => {
    setBusy(true); setError('')
    try { await post(at); window.location.reload() } catch (e) { setError(errorMessage(e)); setBusy(false) }
  }
  return (
    <div className="page">
      <div className="page-head"><h1>💻 Play in browser</h1></div>
      <Card title="Add the emulator once">
        <p>With an emulator you can play your games right here, without your C64. This app doesn't include one, so it has to be downloaded once{bytes ? ` (${formatBytes(bytes)})` : ''}. After that it works without the internet.</p>
        <p className="muted small">You get EmulatorJS and VICE, two free open-source programs (GPL), from registry.npmjs.org. VICE has the C64's own
          system software (its ROMs) inside. The files are checked before they are used, and you can remove them again in Settings → Game library.</p>
        {error && <p className="error-text" role="alert">{error}</p>}
        <button className="btn btn-primary" disabled={busy} onClick={() => void add()}>{busy ? 'Adding…' : 'Download and add'}</button>
      </Card>
    </div>
  )
}

/** The line in Settings that takes the emulator out again. */
export function BrowserPlayRemove() {
  const toast = useToast()
  const [sure, setSure] = useState(false)
  if (!BROWSER_PLAY) return null
  const remove = async () => {
    try { await request('DELETE', at); window.location.reload() } catch (e) { toast(errorMessage(e), 'error') }
  }
  return (
    <p className="small">Play in browser is added. {sure
      ? <>Remove the emulator? Your games and saves stay. <button className="btn btn-sm" onClick={() => void remove()}>Remove</button> <button className="btn btn-ghost btn-sm" onClick={() => setSure(false)}>Keep it</button></>
      : <button className="link" onClick={() => setSure(true)}>Remove the emulator</button>}</p>
  )
}
