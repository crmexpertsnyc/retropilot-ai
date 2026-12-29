import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { errorMessage } from '../services/api'
import { installUpdate, updateLater, useAppUpdate } from '../services/appUpdate'
import { updateNews, updateRead } from '../services/intro'
import { Spinner } from './common'
import { useToast } from './Toasts'

/** The one button that installs the new version, wherever it is shown. */
export function UpdateButton({ small = false }: { small?: boolean }) {
  const toast = useToast()
  const { st, phase } = useAppUpdate()
  if (!st?.newer || st.packaged) return null
  const size = small ? 'btn-sm' : 'btn-update'
  if (!st.canApply) return <Link className={`btn btn-primary ${size}`} to="/settings#updates-app">How to update</Link>
  return <button className={`btn btn-primary ${size}`} disabled={phase === 'installing'} onClick={() => installUpdate().catch((e) => toast(errorMessage(e), 'error'))}>
    {phase === 'installing' ? <><Spinner /> Updating…</> : 'Update now'}</button>
}

/** After an update, until OK is pressed: which version this is now. */
function Updated({ version }: { version: string }) {
  const [show, setShow] = useState(() => updateNews(version))
  if (!show) return null
  return (
    <div className="update-banner" role="status">
      <div className="grow"><strong>RetroPilot was updated</strong><span>You now have version {version}. Your settings, library and saves are as you left them.</span></div>
      <button className="btn btn-primary" onClick={() => { updateRead(version); setShow(false) }}>OK</button>
    </div>
  )
}

/** On top of every page while a newer version is out. "Later" leaves a small button in the top bar until the browser is closed. */
export function UpdateBanner({ place }: { place: 'page' | 'topbar' }) {
  const { st, phase, later } = useAppUpdate()
  const { pathname } = useLocation()
  if (place === 'page' && st && !st.newer && phase === 'idle') return <Updated version={st.version} />
  if (!st || st.packaged || (!st.newer && phase === 'idle')) return null
  const small = phase === 'idle' && (later === st.latest || pathname.startsWith('/emulate/'))
  if (place === 'topbar') return small ? <UpdateButton small /> : null
  if (small) return null
  return (
    <div className="update-banner" role="status">
      <div className="grow">
        <strong>{phase === 'installing' ? `Installing ${st.latest ?? 'the new version'}…` : phase === 'slow' ? 'The update takes longer than it should' : `A new version is ready: ${st.latest ?? ''}`}</strong>
        <span>{phase === 'installing' ? 'RetroPilot restarts by itself, and this page then shows the new version. That can take a few minutes. Keep it open.'
          : phase === 'slow' ? <>Reload this page. If the version is still {st.version}, look in <code>backend/data/logs/update.log</code> on the computer RetroPilot runs on.</>
            : <>You have {st.version}. Your settings, library and saves are kept.{st.url && <> <a href={st.url} target="_blank" rel="noopener noreferrer">What&apos;s new</a></>}</>}</span>
      </div>
      {phase === 'slow' ? <button className="btn btn-primary btn-update" onClick={() => window.location.reload()}>Reload</button> : <UpdateButton />}
      {phase === 'idle' && <button className="btn btn-ghost" onClick={updateLater}>Later</button>}
    </div>
  )
}
