import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { errorMessage } from '../services/api'
import { askUpdate, installUpdate, REPAIR, updateLater, useAppUpdate } from '../services/appUpdate'
import { updateNews, updateRead } from '../services/intro'
import { Modal, Spinner } from './common'
import { useToast } from './Toasts'

/** The one button that installs the new version, wherever it is shown. */
export function UpdateButton({ small = false }: { small?: boolean }) {
  const { st, phase } = useAppUpdate()
  if (!st?.newer || st.packaged) return null
  const size = small ? 'btn-sm' : 'btn-update'
  if (!st.canApply) return <Link className={`btn btn-primary ${size}`} to="/settings#updates-app">How to update</Link>
  return <button className={`btn btn-primary ${size}`} disabled={phase === 'installing'} onClick={() => askUpdate()}>
    {phase === 'installing' ? <><Spinner /> Updating…</> : 'Update now'}</button>
}

/** Asks before the update, or says where the button works. */
function AskUpdate() {
  const toast = useToast()
  const { st, asking } = useAppUpdate()
  const no = () => askUpdate(false)
  if (!st) return null
  const here = `http://localhost:${window.location.port || '80'}/settings#updates-app`
  if (st.mayApply === false) return (
    <Modal open={asking} title="Update on RetroPilot's own computer" onClose={no}
      footer={<><button className="btn" onClick={no}>Close</button><a className="btn btn-primary" href={here}>I am on that computer</a></>}>
      <p>For safety, other devices can&apos;t install updates. The address in your browser now counts as another device, even on the same computer.</p>
      <p>On the computer RetroPilot runs on, open <a href={here}>{here}</a> and press Update now there.</p>
      <p className="muted small">To update from here: set a password under Settings → Phones and password, and sign in.</p>
    </Modal>
  )
  const yes = () => { no(); installUpdate().catch((e) => toast(errorMessage(e), 'error')) }
  return (
    <Modal open={asking} title={`Install ${st.latest ?? 'the new version'}?`} onClose={no}
      footer={<><button className="btn" onClick={no}>Not now</button><button className="btn btn-primary" onClick={yes}>Install now</button></>}>
      <p>RetroPilot restarts by itself. It takes a few minutes. Your settings, library and saves are kept.</p>
    </Modal>
  )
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
  const { st, phase, later, step } = useAppUpdate()
  const { pathname } = useLocation()
  if (place === 'page' && phase === 'failed' && st) return (
    <div className="update-banner" role="alert">
      <div className="grow">
        <strong>The update did not work</strong>
        <span>{step}</span>
        <span>This always works: open PowerShell on the computer RetroPilot runs on, paste this line and press Enter. Your settings, library and saves are kept.</span>
        <code>{REPAIR}</code>
      </div>
      <UpdateButton />
      <AskUpdate />
    </div>
  )
  if (place === 'page' && st && !st.newer && phase === 'idle') return <Updated version={st.version} />
  if (!st || st.packaged || (!st.newer && phase === 'idle')) return null
  const small = phase === 'idle' && (later === st.latest || pathname.startsWith('/emulate/'))
  if (place === 'topbar') return small ? <UpdateButton small /> : null
  if (small) return <AskUpdate />
  return (
    <div className="update-banner" role="status">
      <div className="grow">
        <strong>{phase === 'installing' ? `Installing ${st.latest ?? 'the new version'}…` : phase === 'slow' ? 'The update takes longer than it should' : `A new version is ready: ${st.latest ?? ''}`}</strong>
        <span>{phase === 'installing' ? `${step ? `Now: ${step}. ` : ''}RetroPilot restarts by itself, and this page then shows the new version. That can take a few minutes. Keep it open.`
          : phase === 'slow' ? <>Reload this page. If the version is still {st.version}, look in <code>backend/data/logs/update.log</code> on the computer RetroPilot runs on.</>
            : <>You have {st.version}. Your settings, library and saves are kept.{st.url && <> <a href={st.url} target="_blank" rel="noopener noreferrer">What&apos;s new</a></>}</>}</span>
      </div>
      {phase === 'slow' ? <button className="btn btn-primary btn-update" onClick={() => window.location.reload()}>Reload</button> : <UpdateButton />}
      {phase === 'idle' && <button className="btn btn-ghost" onClick={updateLater}>Later</button>}
      <AskUpdate />
    </div>
  )
}
