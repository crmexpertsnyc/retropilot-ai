import { useState } from 'react'
import { FORMATIONS, MAX_LEVELS, MAX_WAVES, ROW, enemies, mixKey, mixOf, mixes, moved, places, seconds, wave } from '../services/levelPlan'
import type { Formation, Kind, Level, Wave } from '../services/levelPlan'

/** How a wave comes down: the first enemy is the lowest. */
function Picture({ v }: { v: Wave }) {
  const xs = places(v).slice(0, 14)
  const gap = v.formation === 'row' ? 0 : Math.min(9, 52 / Math.max(xs.length - 1, 1))
  return (
    <svg className="gs-wave-pic" viewBox="0 0 100 64" aria-hidden="true">
      {xs.map((x, i) => <circle key={i} className={`gs-${v.enemies[i % v.enemies.length] satisfies Kind}`} cx={4 + x * 92} cy={(v.formation === 'row' ? 32 : 58) - i * gap} r={3.2} />)}
    </svg>
  )
}

function Num({ label, value, min, max, step = 1, set }: { label: string; value: number; min: number; max: number; step?: number; set: (n: number) => void }) {
  const [text, setText] = useState<string | null>(null)
  const done = () => {
    if (text !== null && text !== '' && Number.isFinite(Number(text))) set(Math.min(max, Math.max(min, Number(text))))
    setText(null)
  }
  return <label className="field">{label}<input type="number" min={min} max={max} step={step} value={text ?? String(value)}
    onChange={(e) => { setText(e.target.value); const n = Number(e.target.value); if (e.target.value !== '' && n >= min && n <= max) set(n) }} onBlur={done} /></label>
}

/** A drawing belongs to one version of the design. When that changes in another way, it is dropped. */
export function LevelEditor({ plan, version, own, busy, save, tryLevel, onDirty }: {
  plan: Level[]; version: number; own: boolean; busy: boolean; save: (plan: Level[]) => Promise<void>; tryLevel?: (level: number, plan: Level[]) => void; onDirty: (version: number | null) => void
}) {
  const [drawn, setDrawn] = useState<{ version: number; levels: Level[] } | null>(null)
  const [at, setAt] = useState(0)
  const draft = drawn?.version === version ? drawn.levels : null
  const levels = draft ?? plan
  const n = Math.min(at, levels.length - 1)
  const level = levels[n]
  const change = (next: Level[]) => { setDrawn({ version, levels: next }); onDirty(version) }
  const undo = () => { setDrawn(null); onDirty(null) }
  const put = (values: Partial<Level>) => change(levels.map((l, i) => i === n ? { ...l, ...values } : l))
  const putWave = (i: number, values: Partial<Wave>) => put({ waves: level.waves.map((v, j) => j === i ? wave(values, v) : v) })
  const time = seconds(level)
  const tooLong = levels.findIndex((l) => seconds(l) > 180)
  const bosses = levels.filter((l) => l.boss).length
  return (
    <div className="gs-levels">
      <p className="muted">{own ? 'These levels are made by hand.' : 'These levels are made from the numbers of the design. Change one, and all of them are kept as you see them here.'}</p>
      <div className="gs-tabs" role="group" aria-label="Level">
        {levels.map((l, i) => <button key={i} type="button" className={`btn btn-sm ${i === n ? 'btn-primary' : ''}`} aria-pressed={i === n} aria-label={`Level ${i + 1}${l.boss ? ', with a boss' : ''}`} onClick={() => setAt(i)}>{i + 1}{l.boss && ' ★'}</button>)}
      </div>
      <h3>Level {n + 1}</h3>
      <p className="muted small">{enemies(level)} enemies come in about {Math.round(time)} seconds{level.boss && ', then a boss'}.</p>
      <div className="gs-form">
        <Num key={`s${n}`} label="Enemy speed %" value={level.speed} min={40} max={200} set={(speed) => put({ speed: Math.round(speed) })} />
        <Num key={`f${n}`} label="Enemy fire %" value={level.fire} min={30} max={250} set={(fire) => put({ fire: Math.round(fire) })} />
      </div>
      <label className="gs-check"><input type="checkbox" checked={level.boss} disabled={!level.boss && bosses >= 10} onChange={(e) => put({ boss: e.target.checked })} />A boss at the end</label>
      <div className="row-actions">
        {tryLevel && <button type="button" className="btn btn-sm" disabled={busy || tooLong >= 0} onClick={() => tryLevel(n + 1, levels)}>Try level {n + 1}</button>}
        <button type="button" className="btn btn-sm" disabled={levels.length >= MAX_LEVELS} onClick={() => { change([...levels.slice(0, n + 1), structuredClone({ ...level, boss: false }), ...levels.slice(n + 1)]); setAt(n + 1) }}>Copy level</button>
        <button type="button" className="btn btn-sm" disabled={n === 0} onClick={() => { change(moved(levels, n, -1)); setAt(n - 1) }}>Move earlier</button>
        <button type="button" className="btn btn-sm" disabled={n === levels.length - 1} onClick={() => { change(moved(levels, n, 1)); setAt(n + 1) }}>Move later</button>
        <button type="button" className="btn btn-sm btn-ghost" disabled={levels.length === 1} onClick={() => { change(levels.filter((_, i) => i !== n)); setAt(Math.max(0, n - 1)) }}>Delete level</button>
      </div>
      <ol className="gs-waves">
        {level.waves.map((v, i) => (
          <li key={`${n}-${i}`}>
            <Picture v={v} />
            <div className="gs-grow">
              <strong>Wave {i + 1}</strong>
              <div className="gs-form">
                <label className="field">Enemies<select value={mixKey(v.enemies)} onChange={(e) => putWave(i, { enemies: mixOf(e.target.value) })}>{mixes(v.enemies).map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></label>
                <label className="field">Formation<select value={v.formation} onChange={(e) => putWave(i, { formation: e.target.value as Formation })}>{FORMATIONS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></label>
                <Num label="How many" value={v.count} min={1} max={v.formation === 'row' ? ROW : 99} set={(count) => putWave(i, { count: Math.round(count) })} />
                {v.formation !== 'row' && <Num label="Seconds between them" value={v.gap / 50} min={0.1} max={5} step={0.1} set={(s) => putWave(i, { gap: Math.round(s * 50) })} />}
                <Num label="Seconds before the wave" value={v.pause / 50} min={0.1} max={5} step={0.1} set={(s) => putWave(i, { pause: Math.round(s * 50) })} />
              </div>
              {v.formation === 'row' ? <p className="muted small">A row waits until the screen is empty.</p>
                : <label className="gs-check"><input type="checkbox" checked={v.wait} onChange={(e) => putWave(i, { wait: e.target.checked })} />Wait until no enemy is left</label>}
              <div className="row-actions">
                <button type="button" className="btn btn-sm" aria-label={`Copy wave ${i + 1}`} disabled={level.waves.length >= MAX_WAVES} onClick={() => put({ waves: [...level.waves.slice(0, i + 1), { ...v }, ...level.waves.slice(i + 1)] })}>Copy</button>
                <button type="button" className="btn btn-sm" aria-label={`Move wave ${i + 1} up`} disabled={i === 0} onClick={() => put({ waves: moved(level.waves, i, -1) })}>Up</button>
                <button type="button" className="btn btn-sm" aria-label={`Move wave ${i + 1} down`} disabled={i === level.waves.length - 1} onClick={() => put({ waves: moved(level.waves, i, 1) })}>Down</button>
                <button type="button" className="btn btn-sm btn-ghost" aria-label={`Delete wave ${i + 1}`} disabled={level.waves.length === 1} onClick={() => put({ waves: level.waves.filter((_, j) => j !== i) })}>Delete</button>
              </div>
            </div>
          </li>
        ))}
      </ol>
      <div className="row-actions">
        <button type="button" className="btn" disabled={level.waves.length >= MAX_WAVES} onClick={() => put({ waves: [...level.waves, wave()] })}>Add a wave</button>
      </div>
      {tooLong >= 0 && <p role="alert">Level {tooLong + 1} is too long. A level lasts at most 3 minutes: use fewer enemies or shorter times.</p>}
      <div className="row-actions">
        <button type="button" className="btn btn-primary" disabled={busy || !draft || tooLong >= 0} onClick={() => void save(levels).then(undo, () => undefined)}>Save levels</button>
        {draft && <button type="button" className="btn btn-ghost" onClick={undo}>Undo</button>}
        {own && !draft && <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => void save([]).catch(() => undefined)}>Make them from the numbers again</button>}
      </div>
    </div>
  )
}
