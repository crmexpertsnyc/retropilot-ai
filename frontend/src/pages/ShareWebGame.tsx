import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useToast } from '../components/Toasts'
import { api, errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import type { WebPlace, WebPlaces } from '../services/gameStudio'
import { WAYS, embedCode, webPackage } from '../services/webGame'
import { zip } from '../services/zip'

/** Everything to put a finished browser game on a website. Nothing is sent anywhere from here. `wait`: why it can't be published yet. */
export function ShareWebGame({ title, file, page, off, wait }: { title: string; file: string; page: () => string | Promise<string>; off?: boolean; wait?: string }) {
  const [address, setAddress] = useState(''), toast = useToast(), code = embedCode(address, title)
  const load = async () => {
    try { const a = document.createElement('a'); a.href = URL.createObjectURL(zip(webPackage(await page(), title))); a.download = `${file}-web.zip`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000) } catch { toast('The package could not be made.', 'error') }
  }
  const copy = async () => { try { await navigator.clipboard.writeText(code); toast('Copied') } catch { toast('Select the code and copy it by hand.', 'error') } }
  return <details><summary>Put it on the web</summary>
    <p>The game is one file, so it runs on any website. Nothing is uploaded unless you press Publish and confirm.</p>
    {wait ? <p className="gs-warn">{wait}</p> : <Publish title={title} file={file} page={page} off={off} />}
    <h4>Or put it there yourself</h4>
    <div className="row-actions"><button type="button" className="btn" disabled={off} onClick={() => void load()}>Download for the web (.zip)</button></div>
    <label className="field">Where will the game be? <span className="muted small">(its address, once it is uploaded)</span><input type="url" value={address} placeholder="https://your-site.com/games/my-game/" onChange={(e) => setAddress(e.target.value)} /></label>
    <label className="field">Embed code for a page of your site<textarea readOnly rows={4} value={code} onFocus={(e) => e.currentTarget.select()} /></label>
    <div className="row-actions"><button type="button" className="btn" onClick={() => void copy()}>Copy the embed code</button></div>
    {WAYS.map(([name, steps]) => <details key={name}><summary>{name}</summary><ol>{steps.map((s) => <li key={s}>{s}</li>)}</ol></details>)}
  </details>
}

const PLACES: Record<WebPlace, { name: string; key: string; field: 'ITCH_API_KEY' | 'VERCEL_TOKEN'; keyHelp: string; target: string; hint: string; first: string; what: (target: string) => string }> = {
  vercel: {
    name: 'Vercel', key: 'Vercel token', field: 'VERCEL_TOKEN', keyHelp: 'On vercel.com: Account Settings, Tokens, Create.', target: 'Name of the project', hint: 'my-game',
    first: 'The game gets an address like my-game.vercel.app. The project is made for you.',
    what: (t) => `The game is sent to your Vercel account as the project “${t}”. Everybody on the internet can open it then. An older version of the same project is replaced.`,
  },
  itch: {
    name: 'itch.io', key: 'itch.io API key', field: 'ITCH_API_KEY', keyHelp: 'On itch.io: Settings, API keys, Generate new API key.', target: 'Address of your page on itch.io', hint: 'yourname.itch.io/my-game',
    first: 'First make the page once on itch.io (Upload new project). It can stay a draft until you like it.',
    what: (t) => `The game is sent to ${t} on itch.io, as the browser version there; an older browser version is replaced. The first time, RetroPilot also fetches itch.io’s own upload tool, butler. Who can see the page is set on itch.io.`,
  },
}

/** Sends the game to the owner's own account, after a look at what goes where. */
function Publish({ title, file, page, off }: { title: string; file: string; page: () => string | Promise<string>; off?: boolean }) {
  const [places, setPlaces] = useState<WebPlaces | null>(null), [open, setOpen] = useState<WebPlace | null>(null), [key, setKey] = useState(''), [target, setTarget] = useState('')
  const [sure, setSure] = useState(false), [busy, setBusy] = useState(false), [problem, setProblem] = useState(''), [change, setChange] = useState(false)
  useEffect(() => { gameStudio.webPlaces().then(setPlaces, () => { /* the zip and the embed code still work */ }) }, [])
  if (!places) return null
  const choose = (w: WebPlace) => { setOpen(open === w ? null : w); setTarget(places.games[file]?.[w]?.target ?? (w === 'vercel' ? file.slice(0, 50) : '')); setKey(''); setSure(false); setProblem(''); setChange(false) }
  const run = async (job: () => Promise<void>) => { setBusy(true); setProblem(''); try { await job() } catch (e) { setProblem(errorMessage(e)) } finally { setBusy(false) } }
  const p = open && PLACES[open], known = open && places.games[file]?.[open], keyed = !!open && places[open] && !change
  return <div>
    <div className="row-actions">{(['vercel', 'itch'] as const).map((w) => <button key={w} type="button" className={`btn ${open === w ? 'btn-primary' : ''}`} aria-expanded={open === w} disabled={busy} onClick={() => choose(w)}>Publish on {PLACES[w].name}</button>)}</div>
    {p && open && <div className="wg-publish">
      {!places.allowed && <p className="gs-warn">Publishing needs the console password, so that nobody else in your network can do it. Set one in <Link to="/settings#password">Settings, Security</Link> and sign in, or do this on the computer RetroPilot runs on.</p>}
      {known && <p>Published on {new Date(known.at).toLocaleString()}: <a href={known.url} target="_blank" rel="noreferrer">{known.url}</a></p>}
      {!places.allowed ? null : !keyed ? <form onSubmit={(e) => { e.preventDefault(); void run(async () => { await api.saveSettings({ [p.field]: key.trim() }); setKey(''); setChange(false); setPlaces(await gameStudio.webPlaces()) }) }}>
        <label className="field">{p.key} <span className="muted small">({p.keyHelp} It stays on the computer RetroPilot runs on.)</span><input type="password" autoComplete="new-password" value={key} onChange={(e) => setKey(e.target.value)} /></label>
        <button className="btn" disabled={busy || key.trim().length < 8}>Save the key</button>
      </form> : <>
        <p className="muted small">{p.first} <button type="button" className="btn btn-sm btn-ghost" disabled={busy} onClick={() => setChange(true)}>Change the key</button>
          <button type="button" className="btn btn-sm btn-ghost" disabled={busy} onClick={() => void run(async () => { await api.saveSettings({ [`CLEAR_${p.field}`]: true }); setPlaces(await gameStudio.webPlaces()) })}>Remove the key</button></p>
        <label className="field">{p.target}<input value={target} placeholder={p.hint} maxLength={120} disabled={busy} onChange={(e) => { setTarget(e.target.value); setSure(false) }} /></label>
        {!sure ? <button type="button" className="btn" disabled={off || busy || !target.trim()} onClick={() => setSure(true)}>Publish {title.split(':')[0]}…</button>
          : <div role="group" aria-label="Confirm"><p>{p.what(target.trim())}</p><div className="row-actions">
            <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void run(async () => { await gameStudio.webPublish(open, { page: await page(), game: file.slice(0, 60), target: target.trim(), agreed: true }); setSure(false); setPlaces(await gameStudio.webPlaces()) })}>{busy ? 'Publishing…' : 'Yes, publish it'}</button>
            <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => setSure(false)}>No</button></div></div>}
        {known?.note && <p className="muted small">{known.note}</p>}
      </>}
      {problem && <p role="alert" className="gs-warn">{problem}</p>}
    </div>}
  </div>
}
