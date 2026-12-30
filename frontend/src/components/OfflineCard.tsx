import { useEffect, useState } from 'react'
import { APP_NAME } from '../edition'
import { api, errorMessage } from '../services/api'
import type { NetworkPlace } from '../services/offline'
import { Card } from './common'
import { useToast } from './Toasts'

const WORDS = { on: 'allowed', stopped: 'stopped', 'home only': 'only at home' }

/** Settings, Internet: the one switch that keeps everything at home, and the list of what it is about. */
export function OfflineCard() {
  const toast = useToast()
  const [now, setNow] = useState<{ on: boolean; places: NetworkPlace[] } | null>(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { api.offline().then(setNow).catch((e) => toast(errorMessage(e), 'error')) }, [toast])
  const turn = async (on: boolean) => {
    setBusy(true)
    try {
      await api.saveSettings({ OFFLINE_MODE: on })
      window.location.reload() // the page itself gets the new rule only when it is loaded again
    } catch (e) { toast(errorMessage(e), 'error'); setBusy(false) }
  }
  return (<>
    <Card title="Offline mode">
      <label className="toggle offline-switch"><input type="checkbox" role="switch" checked={!!now?.on} disabled={!now || busy} onChange={(e) => void turn(e.target.checked)} />
        <strong>Keep {APP_NAME} off the internet</strong></label>
      <p className="small">{now?.on
        ? 'On. Nothing here goes further than your home network. Your games, the emulator, Game Studio, your C64 and your phones at home work as always. News, covers and prices show what was fetched before.'
        : `Off. ${APP_NAME} uses the internet for the things listed below. Switch this on and all of that stops at once, also in the background.`}</p>
      <details><summary>What offline mode can't stop</summary>
        <ul className="small">
          <li>Links you click yourself. They open the other site in your browser.</li>
          <li>Other programs. An AI program on your computer decides by itself whether it goes online. Ollama's cloud models are stopped here.</li>
          <li>Updating {APP_NAME} by hand with the installer.</li>
        </ul>
      </details>
    </Card>
    <Card title="What uses the internet or your network">
      <table className="keys-table net-table"><thead><tr><th>What</th><th>Who it talks to</th><th>When</th><th>Now</th></tr></thead>
        <tbody>{now?.places.map((p) => <tr key={p.what}>
          <td>{p.what}{p.note && <div className="muted small">{p.note}</div>}</td><td>{p.who}</td><td>{p.when}</td>
          <td><span className={`badge ${p.state === 'stopped' ? 'badge-unsupported' : p.state === 'on' ? 'badge-supported' : 'badge-unverified'}`}>{p.where === 'home' ? 'at home' : WORDS[p.state]}</span></td></tr>)}</tbody></table>
    </Card>
  </>)
}
