import { useEffect, useState } from 'react'
import { errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import type { BuildFormat } from '../services/gameStudio'
import { platformApi } from '../services/platformApi'
import type { CopyBody, Volume } from '../services/platformApi'
import { CopyDialog } from './CopyDialog'
import { Modal, Spinner } from './common'

/** What the C64 itself starts when this app asks for it; a TAP is started from the Ultimate's own menu. */
const startsHere = (format: string, kind: Volume['kind']) => (kind === 'teensyrom' ? ['prg', 'crt'].includes(format) : format !== 'tap')

/** A build in every kind of file: to save on this computer, or to copy to the storage of the C64. */
export function BuildFiles({ game, build, title }: { game: string; build: string; title: string }) {
  const [open, setOpen] = useState(false)
  const [formats, setFormats] = useState<BuildFormat[] | null>(null)
  const [problem, setProblem] = useState('')
  const [choosing, setChoosing] = useState(false)
  const [volumes, setVolumes] = useState<Volume[] | null>(null)
  const [format, setFormat] = useState('d64')
  const [to, setTo] = useState<number | null>(null)
  const [folder, setFolder] = useState('')
  const [copy, setCopy] = useState<{ body: CopyBody; kind: Volume['kind'] } | null>(null)
  const needed = open || choosing
  useEffect(() => {
    if (!needed) return
    let live = true
    gameStudio.formats(game, build).then((r) => live && setFormats(r.formats)).catch((e) => live && setProblem(errorMessage(e)))
    return () => { live = false }
  }, [needed, game, build])
  const pick = (v: Volume | undefined) => { setTo(v?.id ?? null); setFolder(v?.folders[0] ?? '') }
  const choose = () => {
    setProblem(''); setVolumes(null); setChoosing(true)
    platformApi.machines().then((m) => {
      const there = m.volumes.filter((v) => v.available && v.writable && v.kind !== 'local')
      setVolumes(there); pick(there[0])
    }).catch((e) => setProblem(errorMessage(e)))
  }
  const usable = (formats ?? []).filter((f) => !f.why)
  const chosen = usable.find((f) => f.id === format) ?? usable[0]
  const target = volumes?.find((v) => v.id === to)
  return <>
    <div className="row-actions"><button className="btn" onClick={choose}>Copy to my C64</button></div>
    <details onToggle={(e) => setOpen(e.currentTarget.open)}><summary>More formats</summary>
      {open && !formats && !problem && <Spinner />}
      <ul className="file-list">{formats?.map((f) => <li key={f.id}>
        {f.why ? <strong>{f.name}</strong> : <a className="btn btn-sm" href={gameStudio.as(game, build, f.id)} download>{f.name}</a>}
        <span className="grow">{f.what}{(f.why ?? f.note) && <span className="muted small"><br />{f.why ?? f.note}</span>}</span>
      </li>)}</ul>
    </details>
    {problem && !choosing && <p role="alert">{problem}</p>}
    <Modal open={choosing} title={`Copy ${title} to the C64`} onClose={() => setChoosing(false)} footer={
      <button className="btn btn-primary" disabled={!target || !chosen} onClick={() => {
        setCopy({ body: { volumeId: target!.id, folder, build: { game, build, format: chosen!.id } }, kind: target!.kind }); setChoosing(false)
      }}>Look what would be copied</button>}>
      {problem && <div className="banner banner-bad" role="alert">{problem}</div>}
      {!problem && (!volumes || !formats) && <Spinner />}
      {volumes?.length === 0 && <p>No storage of a C64 can be written to now. Put a USB stick in the C64, connect it, and allow a folder in Settings, Storage.</p>}
      {target && chosen && <div className="gs-form">
        <label className="field">Format<select value={chosen.id} onChange={(e) => setFormat(e.target.value)}>{usable.map((f) => <option key={f.id} value={f.id}>{f.name}, {f.what}</option>)}</select></label>
        <label className="field">Storage<select value={target.id} onChange={(e) => pick(volumes!.find((v) => v.id === Number(e.target.value)))}>{volumes!.map((v) => <option key={v.id} value={v.id}>{v.label}</option>)}</select></label>
        <label className="field field-wide">Folder<input value={folder} maxLength={200} onChange={(e) => setFolder(e.target.value)} /></label>
      </div>}
      {target && chosen?.note && <p className="muted small">{chosen.note}</p>}
      {target && chosen?.saves && <p className="muted small">High scores are kept on this disk. When this app starts it, the disk is write-protected and new ones are lost.</p>}
      {target && chosen?.id === 'tap' && <p className="muted small">Start it from the menu of the C64 Ultimate.</p>}
    </Modal>
    {copy && <CopyDialog body={copy.body} kind={copy.kind} play={startsHere(copy.body.build!.format, copy.kind) ? { title } : undefined} onClose={() => setCopy(null)} onStarted={() => {}} />}
  </>
}
