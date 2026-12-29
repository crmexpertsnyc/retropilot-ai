import { useState } from 'react'
import { useToast } from '../components/Toasts'
import { WAYS, embedCode, webPackage } from '../services/webGame'
import { zip } from '../services/zip'

/** Everything to put a finished browser game on a website. Nothing is sent anywhere from here. */
export function ShareWebGame({ title, file, page, off }: { title: string; file: string; page: () => string | Promise<string>; off?: boolean }) {
  const [address, setAddress] = useState(''), toast = useToast(), code = embedCode(address, title)
  const load = async () => {
    try { const a = document.createElement('a'); a.href = URL.createObjectURL(zip(webPackage(await page(), title))); a.download = `${file}-web.zip`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000) } catch { toast('The package could not be made.', 'error') }
  }
  const copy = async () => { try { await navigator.clipboard.writeText(code); toast('Copied') } catch { toast('Select the code and copy it by hand.', 'error') } }
  return <details><summary>Put it on the web</summary>
    <p>The game is one file, so it runs on any website. RetroPilot uploads nothing; you decide where it goes.</p>
    <div className="row-actions"><button type="button" className="btn" disabled={off} onClick={() => void load()}>Download for the web (.zip)</button></div>
    <label className="field">Where will the game be? <span className="muted small">(its address, once it is uploaded)</span><input type="url" value={address} placeholder="https://your-site.com/games/my-game/" onChange={(e) => setAddress(e.target.value)} /></label>
    <label className="field">Embed code for a page of your site<textarea readOnly rows={4} value={code} onFocus={(e) => e.currentTarget.select()} /></label>
    <div className="row-actions"><button type="button" className="btn" onClick={() => void copy()}>Copy the embed code</button></div>
    {WAYS.map(([name, steps]) => <details key={name}><summary>{name}</summary><ol>{steps.map((s) => <li key={s}>{s}</li>)}</ol></details>)}
  </details>
}
