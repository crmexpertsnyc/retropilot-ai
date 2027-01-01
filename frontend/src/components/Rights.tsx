import { useState } from 'react'
import { errorMessage, request } from '../services/api'
import { PLATFORMS, RIGHTS } from '../services/rights'
import type { Platform, Rights, RightsTag } from '../services/rights'
import type { Game } from '../shared/types'
import { Card } from './common'
import { useToast } from './Toasts'
import './rights.css'

export function RightsLabel({ rights }: { rights: Rights }) {
  return <span className={`rights rights-${rights.tag}`} title={rights.why ?? RIGHTS[rights.tag].tip}>{RIGHTS[rights.tag].label}</span>
}

/** Which computer a title is for, and what its rights are. */
export function TitleLabels({ platform, rights }: { platform?: Platform; rights?: Rights }) {
  return (
    <div className="places" aria-label="Computer and rights">
      {platform && <span className={`rights platform-${platform}`} title={`For the ${PLATFORMS[platform]}`}>{platform === 'amiga' ? 'Amiga' : 'C64'}</span>}
      {rights && <RightsLabel rights={rights} />}
    </div>
  )
}

/** A title's rights with the proof, and a way to correct them. */
export function RightsCard({ game, onChange }: { game: Game; onChange: (r: Rights) => void }) {
  const toast = useToast()
  const [tag, setTag] = useState<RightsTag | null>(null)
  const [url, setUrl] = useState('')
  const [quote, setQuote] = useState('')
  const r = game.rights
  if (!r) return null
  const save = async (body: { tag: RightsTag | null; url?: string; quote?: string }) => {
    try {
      onChange(await request<Rights>('PUT', `/api/games/${game.id}/rights`, body))
      setTag(null)
      toast('Rights saved', 'ok')
    } catch (e) { toast(errorMessage(e), 'error') }
  }
  return (
    <Card title="Rights">
      <p><RightsLabel rights={r} /> {r.why}</p>
      {r.proof && <p className="small">
        {r.proof.quote && <>“{r.proof.quote}”</>}{r.proof.holder && ` (${r.proof.holder})`}{' '}
        {r.proof.url && <a href={r.proof.url} target="_blank" rel="noopener noreferrer">See the proof ↗</a>}
        {r.proof.checked && <span className="muted"> Checked on {r.proof.checked}.</span>}</p>}
      <div className="chips" role="group" aria-label="Change the rights">
        {(Object.keys(RIGHTS) as RightsTag[]).map((t) => (
          <button key={t} className={`chip ${(tag ?? r.tag) === t ? 'on' : ''}`} aria-pressed={(tag ?? r.tag) === t} title={RIGHTS[t].tip}
            onClick={() => t === r.tag ? setTag(null) : t === 'freeware' ? setTag(t) : void save({ tag: t })}>{RIGHTS[t].label}</button>))}
        {!r.auto && <button className="btn btn-ghost btn-sm" onClick={() => void save({ tag: null })}>Undo my choice</button>}
      </div>
      {tag === 'freeware' && (
        <form className="form-grid" onSubmit={(e) => { e.preventDefault(); void save({ tag, url, quote }) }}>
          <label className="field"><span>Page with the permission or licence</span>
            <input type="url" required placeholder="https://" value={url} onChange={(e) => setUrl(e.target.value)} /></label>
          <label className="field"><span>What it says</span>
            <input required maxLength={500} placeholder="Copy the sentence here" value={quote} onChange={(e) => setQuote(e.target.value)} /></label>
          <button className="btn btn-primary">Save with proof</button>
        </form>)}
    </Card>
  )
}
