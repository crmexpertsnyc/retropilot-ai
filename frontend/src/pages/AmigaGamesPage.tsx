import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { Empty, Spinner } from '../components/common'
import { GetOnItch } from '../components/Pickup'
import { RightsLabel } from '../components/Rights'
import { useToast } from '../components/Toasts'
import { errorMessage, get, post } from '../services/api'
import { money } from '../services/hobbyApi'
import { RIGHTS, filterAmiga, wayToGet } from '../services/rights'
import type { AmigaItem, AmigaList, RightsTag } from '../services/rights'
import './hobby.css'

const PAGE = 60

function Cover({ src }: { src: string | null }) {
  const [broken, setBroken] = useState(false)
  return src && !broken ? <img src={src} alt="" loading="lazy" referrerPolicy="no-referrer" onError={() => setBroken(true)} /> : <span className="no-art">🕹</span>
}

/** Amiga games from Games Coffer, itch.io and the shops. Only titles with a proven permission are added with one click. */
export function AmigaGamesPage() {
  const toast = useToast()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState<AmigaList | null>(null)
  const [busy, setBusy] = useState<string | null>(null)
  const [shown, setShown] = useState(PAGE)
  const f = { q: params.get('q') ?? '', source: params.get('source') ?? '', rights: params.get('rights') ?? '' }
  const set = (k: string, v: string) => {
    setShown(PAGE)
    setParams((p) => { const n = new URLSearchParams(p); if (v) n.set(k, v); else n.delete(k); return n }, { replace: true })
  }
  const load = useCallback(() => get<AmigaList>('/api/amiga-games').then(setData).catch((e) => toast(errorMessage(e), 'error')), [toast])
  useEffect(() => {
    void load()
    window.addEventListener('pickup-added', load)
    return () => window.removeEventListener('pickup-added', load)
  }, [load])
  useEffect(() => {
    if (!data?.loading) return
    const t = window.setTimeout(() => void load(), 3000)
    return () => window.clearTimeout(t)
  }, [data, load])

  const refresh = async () => {
    setBusy('refresh')
    try { setData(await post<AmigaList>('/api/amiga-games/refresh')) } catch (e) { toast(errorMessage(e), 'error') } finally { setBusy(null) }
  }
  const add = async (i: AmigaItem) => {
    setBusy(i.id)
    try {
      await post(`/api/amiga-games/${i.id}/add`)
      toast(`${i.title} is in your library`, 'ok')
      await load()
    } catch (e) { toast(errorMessage(e), 'error') } finally { setBusy(null) }
  }
  const items = useMemo(() => filterAmiga(data?.items ?? [], { q: f.q, source: f.source, rights: f.rights }), [data, f.q, f.source, f.rights])
  const count = (t: RightsTag) => data?.items.filter((i) => i.rights.tag === t).length ?? 0

  const action = (i: AmigaItem) => {
    const link = (label: string, cls = 'btn btn-sm') => <a className={cls} href={i.url} target="_blank" rel="noopener noreferrer">{label}</a>
    switch (wayToGet(i)) {
      case 'play': return <><button className="btn btn-sm btn-primary" onClick={() => navigate(`/emulate/${i.gameId}`)}>💻 Play in browser</button>
        <Link className="btn btn-ghost btn-sm" to={`/games/${i.gameId}`}>In library →</Link></>
      case 'add': return <button className="btn btn-sm btn-primary" disabled={!!busy} onClick={() => void add(i)}
        title="Checks the permission again, downloads the game from Games Coffer and adds it to your library">{busy === i.id ? '⬇ Adding…' : '⬇ Add to library'}</button>
      case 'itch': return <GetOnItch title={i.title} url={i.url} />
      case 'buy': return i.source === 'itch' ? <GetOnItch title={i.title} url={i.url} label="Buy ↗" /> : link('Buy ↗')
      default: return link('Open its page ↗')
    }
  }

  return (
    <div className="page amiga-games">
      <header className="page-head">
        <div>
          <h1>Amiga games</h1>
          <p className="muted">From Games Coffer, itch.io and the shops. They play in your browser. A C64 can't run them.</p>
        </div>
        <button className="btn" onClick={() => void refresh()} disabled={!!busy || data?.loading}>{busy === 'refresh' || data?.loading ? <Spinner /> : '↻'} Check itch.io now</button>
      </header>
      <div className="news-bar">
        <input className="news-search" type="search" placeholder="Search games and makers…" aria-label="Search" value={f.q} onChange={(e) => set('q', e.target.value)} />
        <select aria-label="Source" value={f.source} onChange={(e) => set('source', e.target.value)}>
          <option value="">All sources</option>
          {Object.entries(data?.sources ?? {}).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>
      <div className="chips" role="group" aria-label="Rights">
        <button className={`chip ${f.rights ? '' : 'on'}`} onClick={() => set('rights', '')}>All</button>
        {(['freeware', 'buy', 'link'] as RightsTag[]).map((t) => (
          <button key={t} className={`chip ${f.rights === t ? 'on' : ''}`} aria-pressed={f.rights === t} title={RIGHTS[t].tip}
            onClick={() => set('rights', f.rights === t ? '' : t)}>{RIGHTS[t].label} ({count(t)})</button>))}
      </div>
      {data?.error && <p className="muted small">{data.error}</p>}
      {!data ? <Spinner /> : !items.length ? <Empty>{data.loading ? 'Reading itch.io…' : 'No games match.'}</Empty> : (
        <>
          <p className="muted small">{items.length} game{items.length === 1 ? '' : 's'}</p>
          <div className="store-grid">
            {items.slice(0, shown).map((i) => (
              <article key={i.id} className="store-card">
                <div className="store-cover"><Cover src={i.image} /></div>
                <strong title={i.title}>{i.title}</strong>
                <span className="muted small">{[i.maker, i.year, data.sources[i.source]].filter(Boolean).join(' · ')}</span>
                <div className="places"><RightsLabel rights={i.rights} /></div>
                {i.rights.proof?.url && <p className="proof small"><a href={i.rights.proof.url} target="_blank" rel="noopener noreferrer">Permission of {i.rights.proof.holder} ↗</a></p>}
                {i.price !== null && <span className="store-price">{money(i.price, i.currency)}</span>}
                <div>{action(i)}</div>
              </article>))}
          </div>
          {items.length > shown && <button className="btn store-more" onClick={() => setShown(shown + PAGE)}>Show more ({items.length - shown})</button>}
        </>)}
      {data?.checkedAt && <p className="muted small">itch.io was read on {new Date(data.checkedAt).toLocaleString()}.</p>}
    </div>
  )
}
