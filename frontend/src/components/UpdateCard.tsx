import { APP_NAME } from '../edition'
import { useEffect, useState } from 'react'
import { api, errorMessage, post } from '../services/api'
import { setUpdate, useAppUpdate } from '../services/appUpdate'
import type { UpdateStatus } from '../services/appUpdate'
import { Card, Spinner } from './common'
import { useToast } from './Toasts'
import { UpdateButton } from './UpdateBanner'

/** ⬆ About & updates: this version, the last update check, "Update now" (Windows) or the command to run. */

export function UpdateCard() {
  const toast = useToast()
  const { st } = useAppUpdate()
  const [repo, setRepo] = useState('')
  const [busy, setBusy] = useState('')
  const known = st?.repo
  useEffect(() => { if (known !== undefined) setRepo(known) }, [known])

  const run = async (what: string, fn: () => Promise<void>) => {
    setBusy(what)
    try { await fn() } catch (e) { toast(errorMessage(e), 'error') } finally { setBusy('') }
  }
  const check = () => run('check', async () => {
    if (repo !== st?.repo) await api.saveSettings({ UPDATE_REPO: repo.trim() } as never)
    const s = await post<UpdateStatus>('/api/system/update/check')
    setUpdate(s)
    toast(s.error ? s.error : s.newer ? `A newer version is available: ${s.latest}` : "You're up to date", s.error ? 'error' : 'ok')
  })
  if (!st) return null
  if (st.packaged) return (
    <Card title="⬆ About & updates" className="update-card">
      <p>{APP_NAME} <b>{st.version}</b></p>
      <p className="muted small">To update, run the newer installer. It replaces this version and keeps your settings, library and saves.</p>
    </Card>
  )
  return (
    <Card title="⬆ About & updates" className="update-card">
      <p>Version <b>{st.version}</b>
        {st.checkedAt && <span className="muted small"> · checked {new Date(st.checkedAt).toLocaleString()}</span>}</p>
      {st.newer && (
        <p className="update-new">🎉 <b>A newer version is available{st.latest ? `: ${st.latest}` : ''}.</b>
          {st.url && <> <a href={st.url} target="_blank" rel="noopener noreferrer">What's new ↗</a></>}</p>
      )}
      {st.newer && st.canApply && <p><UpdateButton /></p>}
      {st.error && <p className="muted small">⚠ {st.error}</p>}
      <div className="row-actions">
        <button className="btn btn-sm" onClick={check} disabled={!!busy}>{busy === 'check' ? <Spinner /> : '🔍'} Check now</button>
      </div>
      {st.newer && !st.canApply && <p className="small">To update, run on the console's computer: <code>{st.command}</code></p>}
      <p className="muted small">Checked daily (Settings → Sources & updates). Nothing is installed without you pressing Update now.
        Your settings, library and saves are kept.</p>
      <details><summary>Where updates come from</summary>
        <label className="field"><span>GitHub project, owner/name{st.git && <span className="muted small"> (optional for git copies)</span>}</span>
          <input value={repo} onChange={(e) => setRepo(e.target.value)} placeholder="owner/name" maxLength={120} /></label>
        <p className="muted small">Press Check now to save it.</p></details>
    </Card>
  )
}
