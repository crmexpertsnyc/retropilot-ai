import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { errorMessage } from '../services/api'
import { tidy } from '../services/tidy'
import { addedText } from '../services/tidyAdded'
import type { TidyAddJob, TidyPlan } from '../services/tidy'
import { Card, Modal, formatBytes } from './common'
import { useToast } from './Toasts'

export interface TidyLibrary {
  plan: TidyPlan | null; error: string | null; job: TidyAddJob | null; busy: boolean; add: (ids: number[]) => void; stop: () => void
}

/** Which games of the report are in the library, and adding the ones that are not. Looked up again when an answer changed the report. */
export function useTidyLibrary(revised: string | null): TidyLibrary {
  const toast = useToast()
  const [plan, setPlan] = useState<TidyPlan | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [job, setJob] = useState<TidyAddJob | null>(null)
  const [sending, setSending] = useState(false)
  const load = useCallback(() => tidy.plan().then((p) => { setPlan(p); setError(null) }).catch((e) => setError(errorMessage(e))), [])
  useEffect(() => {
    void load()
    tidy.addJob().then((j) => { if (j.running) setJob(j) }).catch(() => {})        // started before this page was opened
  }, [load, revised])
  const running = !!job?.running
  useEffect(() => {
    if (!running) return
    const t = window.setInterval(() => {
      tidy.addJob().then((j) => {
        setJob(j)
        if (!j.running) { toast(addedText(j), j.failed.length ? 'info' : 'ok'); void load() }
      }).catch(() => {})
    }, 500)
    return () => window.clearInterval(t)
  }, [running, load, toast])
  const add = (ids: number[]) => {
    if (!plan?.at) return
    setSending(true)
    tidy.add(plan.at, ids).then(setJob).catch((e) => toast(errorMessage(e), 'error')).finally(() => setSending(false))
  }
  return { plan, error, job, busy: running || sending, add, stop: () => { tidy.addStop().catch((e) => toast(errorMessage(e), 'error')) } }
}

export function AddGames({ lib }: { lib: TidyLibrary }) {
  const { plan, job } = lib
  const [open, setOpen] = useState(false)
  const [picked, setPicked] = useState<Set<number>>(new Set())
  if (lib.error) return <Card title="Your library"><p className="error-text">{lib.error}</p></Card>
  if (!plan) return <Card title="Your library"><p className="muted" role="status">Comparing with your library…</p></Card>
  if (plan.scanAgain) return <Card title="Your library"><p>This report is from an earlier version of RetroPilot. Press <b>Scan again</b> above, then you can add the games to your library.</p></Card>
  const missing = plan.missing, there = Object.keys(plan.inLibrary).length
  const extras = missing.filter((m) => !m.suggested).length
  const choose = () => { setPicked(new Set(missing.filter((m) => m.suggested).map((m) => m.id))); setOpen(true) }
  const toggle = (id: number) => setPicked((old) => { const s = new Set(old); if (!s.delete(id)) s.add(id); return s })
  const size = missing.reduce((sum, m) => sum + (picked.has(m.id) ? m.size : 0), 0)
  return (
    <Card title="Your library">
      <p>{there.toLocaleString()} of these games {there === 1 ? 'is' : 'are'} in your library.{' '}
        {missing.length ? <><b>{missing.length.toLocaleString()}</b> {missing.length === 1 ? 'is' : 'are'} not.{extras > 0 && ` ${extras.toLocaleString()} of those ${extras === 1 ? 'looks' : 'look'} like another version or an extra from the same zip.`}</> : 'Every ready game is there.'}</p>
      {missing.length > 0 && !lib.busy && <button className="btn btn-primary" onClick={choose}>Add to my library…</button>}
      {job?.running && (
        <div className="tidy-run row-actions">
          <progress max={job.total || 1} value={job.done} aria-label="Adding games" />
          <span role="status">{job.done} of {job.total} added</span>
          <button className="btn btn-sm" onClick={lib.stop}>Stop</button>
        </div>
      )}
      {job && !job.running && job.added.length > 0 && <p className="small" role="status">{addedText(job)} <Link to="/library?sort=added">See them in your library</Link></p>}
      {job && !job.running && job.failed.map((f) => <p key={f.id} className="error-text small">{f.title}: {f.why}</p>)}
      <Modal open={open} title="Add to my library" onClose={() => setOpen(false)} footer={<>
        <button className="btn" onClick={() => setOpen(false)}>Cancel</button>
        <button className="btn btn-primary" disabled={!picked.size || lib.busy} onClick={() => { setOpen(false); lib.add([...picked]) }}>Add {picked.size.toLocaleString()} {picked.size === 1 ? 'game' : 'games'}</button>
      </>}>
        <p className="muted">The picked version of each game is copied into your library ({formatBytes(size)}). Your own files stay where they are.</p>
        <div className="row-actions">
          <button className="btn btn-sm" onClick={() => setPicked(new Set(missing.map((m) => m.id)))}>Select all</button>
          <button className="btn btn-sm" onClick={() => setPicked(new Set())}>Select none</button>
        </div>
        <ul className="tidy-pick">{missing.map((m) => (
          <li key={m.id}><label>
            <input type="checkbox" checked={picked.has(m.id)} onChange={() => toggle(m.id)} />
            <span><b>{m.title}</b> <span className="muted small">{m.format.toUpperCase()}{m.disks > 1 && `, ${m.disks} disks`} · {m.from}</span>
              {m.why && <span className="muted small"><br />{m.why}</span>}</span>
          </label></li>))}</ul>
      </Modal>
    </Card>
  )
}
