import { useCallback, useEffect, useState } from 'react'
import { Card, Spinner } from '../components/common'
import { errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import type { Cover, Covers } from '../services/gameStudio'

const same = (a: Cover | null, b: Cover) => !!a && a.picture === b.picture && a.layout === b.layout && a.line === b.line

/** Covers made from the game's own pictures. A person chooses one; it goes into the package and to the game in the library. */
export function CoverPicker({ id, version, tested, busy }: { id: string; version: number; tested: string; busy: boolean }) {
  const [open, setOpen] = useState(false)
  const [all, setAll] = useState<Covers | null>(null)
  const [now, setNow] = useState<Cover | null>(null)
  const [line, setLine] = useState('')
  const [working, setWorking] = useState(false)
  const [problem, setProblem] = useState('')

  const show = useCallback((r: Covers) => {
    setAll(r)
    const start = r.chosen && !r.gone ? { picture: r.chosen.picture, layout: r.chosen.layout, line: r.chosen.line } : r.suggestions[0]
    setNow(start); setLine(start.line)
  }, [])
  useEffect(() => {
    if (!open) return
    let live = true
    gameStudio.covers(id).then((r) => live && show(r), (e) => live && setProblem(errorMessage(e)))
    return () => { live = false }
  }, [open, id, version, tested, show])
  // the picture follows the text when the typing stops, not with each letter
  useEffect(() => {
    if (!now || now.line === line) return
    const t = setTimeout(() => setNow({ ...now, line }), 400)
    return () => clearTimeout(t)
  }, [line, now])

  const go = async (job: () => Promise<Covers>, after?: (r: Covers) => void) => {
    setWorking(true); setProblem('')
    try { const r = await job(); setAll(r); after?.(r) } catch (e) { setProblem(errorMessage(e)) } finally { setWorking(false) }
  }
  const stamp = all ? `${all.version}-${tested}-${all.own ?? ''}` : ''
  const take = (c: Cover) => { setNow(c); setLine(c.line) }
  const wish = now && { ...now, line }
  const kept = !!all?.chosen && !all.gone && !!wish && same(all.chosen, wish)
  return (
    <Card title="Cover" actions={all?.chosen && !all.gone ? <span className="badge badge-supported">Chosen</span> : undefined}>
      <p className="muted">Covers made from the pictures of your game, for itch.io, the library and a printed box. No AI is used, and nothing is uploaded.</p>
      <details onToggle={(e) => setOpen(e.currentTarget.open)}>
        <summary>Choose a cover</summary>
        {problem && <p role="alert">{problem}</p>}
        {!all && !problem && <Spinner />}
        {all?.gone && <p role="status">The picture of the cover you chose is no longer in the game. Choose a cover again.</p>}
        {all && now && wish && <>
          <ul className="gs-covers" aria-label="Suggestions">{all.suggestions.map((c, i) => (
            <li key={`${c.picture}${c.layout}`}><button type="button" className={same(now, c) ? 'on' : ''} aria-pressed={same(now, c)} onClick={() => take(c)}
              aria-label={`Suggestion ${i + 1}: ${all.pictures.find((p) => p.id === c.picture)?.name}, ${all.layouts.find((l) => l.id === c.layout)?.name}`}>
              <img loading="lazy" width={630} height={500} src={gameStudio.cover(id, c, 'itch', stamp)} alt="" /></button></li>))}</ul>
          <div className="gs-cover">
            <img width={630} height={500} src={gameStudio.cover(id, now, 'itch', stamp)} alt="The cover for itch.io" />
            <img width={600} height={800} src={gameStudio.cover(id, now, 'library', stamp)} alt="The cover for the library" />
          </div>
          <div className="gs-form">
            <label className="field">Picture<select value={now.picture} onChange={(e) => setNow({ ...wish, picture: e.target.value })}>
              {all.pictures.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
            <label className="field">Layout<select value={now.layout} onChange={(e) => setNow({ ...wish, layout: e.target.value })}>
              {all.layouts.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select></label>
            <label className="field">Text<input value={line} maxLength={48} list={`lines-${id}`} onChange={(e) => setLine(e.target.value)} /></label>
            <datalist id={`lines-${id}`}>{all.lines.map((l) => <option key={l} value={l} />)}</datalist>
          </div>
          <div className="row-actions">
            <button className="btn btn-primary" disabled={busy || working || kept} onClick={() => void go(() => gameStudio.setCover(id, wish), () => setNow(wish))}>{kept ? 'This is your cover' : 'Use this cover'}</button>
            <label className="btn gs-file">{working ? 'Working…' : 'Your own picture'}
              <input type="file" accept="image/png,image/jpeg,image/gif,image/webp,image/bmp" disabled={busy || working}
                onChange={(e) => { const file = e.target.files?.[0]; e.target.value = ''; if (file) void go(() => gameStudio.ownCover(id, file), () => setNow({ ...wish, picture: 'own' })) }} /></label>
            {all.chosen && <button className="btn btn-ghost" disabled={busy || working} onClick={() => void go(() => gameStudio.noCover(id))}>Use the automatic cover</button>}
          </div>
          <p>Save this cover: {all.sizes.map((s, i) => <span key={s.id}>{i > 0 && ', '}<a href={`${gameStudio.cover(id, wish, s.id, stamp)}&download=true`} download>{s.name}</a> <span className="muted small">{s.width} × {s.height}</span></span>)}</p>
          <p className="muted small">The cover you choose goes into the next package you make. Use only a picture that is yours or that you may use.</p>
        </>}
      </details>
    </Card>)
}
