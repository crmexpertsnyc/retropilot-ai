import { useState } from 'react'
import type { ReactNode } from 'react'
import { GUESTS, HAZARDS, MOST_HAZARDS, SCENES, MAX_LANE_LEVELS, laneSeconds, mix, share } from '../services/lanePlan'
import type { LaneLevel } from '../services/lanePlan'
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

export function Num({ label, value, min, max, step = 1, set }: { label: string; value: number; min: number; max: number; step?: number; set: (n: number) => void }) {
  const [text, setText] = useState<string | null>(null)
  const done = () => {
    if (text !== null && text !== '' && Number.isFinite(Number(text))) set(Math.min(max, Math.max(min, Number(text))))
    setText(null)
  }
  return <label className="field">{label}<input type="number" min={min} max={max} step={step} value={text ?? String(value)}
    onChange={(e) => { setText(e.target.value); const n = Number(e.target.value); if (e.target.value !== '' && n >= min && n <= max) set(n) }} onBlur={done} /></label>
}

export interface LevelEditorProps<L> {
  plan: L[]; version: number; own: boolean; busy: boolean; save: (plan: L[]) => Promise<void>; tryLevel?: (level: number, plan: L[]) => void; onDirty: (version: number | null) => void
}

/** What every kind of level has: tabs, copy, move, delete, try, save. A drawing belongs to one version of the design. When that changes in another way, it is dropped. */
export function Levels<L extends object>({ plan, version, own, busy, save, tryLevel, onDirty, max, word = 'Level', time, mark, fresh, wrong, children }: LevelEditorProps<L> & {
  /** What a level is called in this kind of game. */
  word?: string
  max: number; time: (level: L) => number; mark: (level: L) => string; fresh: (copy: L) => L
  /** What has to be put right before this level can be saved. */
  wrong?: (level: L) => string
  children: (level: L, n: number, put: (values: Partial<L>) => void, levels: L[]) => ReactNode
}) {
  const [drawn, setDrawn] = useState<{ version: number; levels: L[] } | null>(null)
  const [at, setAt] = useState(0)
  const draft = drawn?.version === version ? drawn.levels : null
  const levels = draft ?? plan
  const n = Math.min(at, levels.length - 1)
  const level = levels[n]
  const change = (next: L[]) => { setDrawn({ version, levels: next }); onDirty(version) }
  const undo = () => { setDrawn(null); onDirty(null) }
  const put = (values: Partial<L>) => change(levels.map((l, i) => i === n ? { ...l, ...values } : l))
  const tooLong = levels.findIndex((l) => time(l) > 180)
  const bad = levels.findIndex((l) => wrong?.(l))
  const stop = tooLong >= 0 || bad >= 0, one = word.toLowerCase(), many = `${one}s`
  return (
    <div className="gs-levels">
      <p className="muted">{own ? `These ${many} are made by hand.` : `These ${many} are made from the numbers of the design. Change one, and all of them are kept as you see them here.`}</p>
      <div className="gs-tabs" role="group" aria-label={word}>
        {levels.map((l, i) => <button key={i} type="button" className={`btn btn-sm ${i === n ? 'btn-primary' : ''}`} aria-pressed={i === n} aria-label={`${word} ${i + 1}${mark(l) && ', with a boss'}`} onClick={() => setAt(i)}>{i + 1}{mark(l)}</button>)}
      </div>
      <h3>{word} {n + 1}</h3>
      <div className="row-actions">
        {tryLevel && <button type="button" className="btn btn-sm" disabled={busy || stop} onClick={() => tryLevel(n + 1, levels)}>Try {one} {n + 1}</button>}
        <button type="button" className="btn btn-sm" disabled={levels.length >= max} onClick={() => { change([...levels.slice(0, n + 1), fresh(structuredClone(level)), ...levels.slice(n + 1)]); setAt(n + 1) }}>Copy {one}</button>
        <button type="button" className="btn btn-sm" disabled={n === 0} onClick={() => { change(moved(levels, n, -1)); setAt(n - 1) }}>Move earlier</button>
        <button type="button" className="btn btn-sm" disabled={n === levels.length - 1} onClick={() => { change(moved(levels, n, 1)); setAt(n + 1) }}>Move later</button>
        <button type="button" className="btn btn-sm btn-ghost" disabled={levels.length === 1} onClick={() => { change(levels.filter((_, i) => i !== n)); setAt(Math.max(0, n - 1)) }}>Delete {one}</button>
      </div>
      {children(level, n, put, levels)}
      {tooLong >= 0 && <p role="alert">Level {tooLong + 1} is too long. A level lasts at most 3 minutes: use fewer {'waves' in level ? 'enemies' : 'people'} or shorter times.</p>}
      {bad >= 0 && <p role="alert">{word} {bad + 1}: {wrong?.(levels[bad])}</p>}
      <div className="row-actions">
        <button type="button" className="btn btn-primary" disabled={busy || !draft || stop} onClick={() => void save(levels).then(undo, () => undefined)}>Save {many}</button>
        {draft && <button type="button" className="btn btn-ghost" onClick={undo}>Undo</button>}
        {own && !draft && <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => void save([]).catch(() => undefined)}>Make them from the numbers again</button>}
      </div>
    </div>
  )
}

/** Levels of a space shooter: waves of enemies. */
export function LevelEditor(props: LevelEditorProps<Level>) {
  return (
    <Levels {...props} max={MAX_LEVELS} time={seconds} mark={(l) => l.boss ? ' ★' : ''} fresh={(l) => ({ ...l, boss: false })}>
      {(level, n, put, levels) => {
        const bosses = levels.filter((l) => l.boss).length
        const putWave = (i: number, values: Partial<Wave>) => put({ waves: level.waves.map((v, j) => j === i ? wave(values, v) : v) })
        return <>
          <p className="muted small">{enemies(level)} enemies come in about {Math.round(seconds(level))} seconds{level.boss && ', then a boss'}.</p>
      <div className="gs-form">
        <Num key={`s${n}`} label="Enemy speed %" value={level.speed} min={40} max={200} set={(speed) => put({ speed: Math.round(speed) })} />
        <Num key={`f${n}`} label="Enemy fire %" value={level.fire} min={30} max={250} set={(fire) => put({ fire: Math.round(fire) })} />
      </div>
      <label className="gs-check"><input type="checkbox" checked={level.boss} disabled={!level.boss && bosses >= 10} onChange={(e) => put({ boss: e.target.checked })} />A boss at the end</label>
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
        </>
      }}
    </Levels>
  )
}

/** Levels of a lane game: who comes, how many, how fast, and to how many counters. */
export function LaneEditor({ guests, hazards, ...props }: LevelEditorProps<LaneLevel> & { guests: string[]; hazards: string[] }) {
  return (
    <Levels {...props} max={MAX_LANE_LEVELS} time={laneSeconds} mark={(l) => l.boss ? ' ★' : ''} fresh={(l) => ({ ...l, boss: false })}>
      {(level, n, put, levels) => <>
        <p className="muted small">{level.boss ? `The boss takes ${level.customers} hits. People come until it is beaten.` : `${level.customers} people come in about ${Math.round(laneSeconds(level))} seconds.`}</p>
        <div className="gs-form" key={n}>
          <label className="field">Name<input value={level.name} maxLength={24} onChange={(e) => put({ name: e.target.value })} /></label>
          <Num label={level.boss ? 'Hits it takes' : 'How many people'} value={level.customers} min={3} max={60} set={(v) => put({ customers: Math.round(v) })} />
          <Num label="Seconds between them" value={level.gap / 50} min={0.3} max={5} step={0.1} set={(v) => put({ gap: Math.round(v * 50) })} />
          <Num label="Speed %" value={level.speed} min={40} max={220} set={(v) => put({ speed: Math.round(v) })} />
          <Num label="Open counters" value={level.lanes} min={2} max={4} set={(v) => put({ lanes: Math.round(v) })} />
        </div>
        <p>Who comes, out of every 8 people:</p>
        <div className="gs-form">
          {GUESTS.map((kind, i) => <Num key={`${n}${kind}`} label={guests[i] ?? kind} value={share(level, kind)} min={0} max={8} set={(v) => put({ who: mix(level, kind, v) })} />)}
        </div>
        <p>What can go wrong in this level (up to {MOST_HAZARDS}):</p>
        {HAZARDS.map((h, i) => <label key={h} className="gs-check"><input type="checkbox" checked={level.hazards.includes(h)} disabled={!level.hazards.includes(h) && new Set(level.hazards).size >= MOST_HAZARDS}
          onChange={(e) => put({ hazards: HAZARDS.filter((x) => x === h ? e.target.checked : level.hazards.includes(x)) })} />{hazards[i] ?? h}</label>)}
        <label className="gs-check"><input type="checkbox" checked={level.boss} onChange={(e) => put({ boss: e.target.checked })} />The boss is here</label>
        <div className="gs-form">
          <label className="field">Backdrop<select value={level.scene} onChange={(e) => put({ scene: e.target.value })}>{SCENES.map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></label>
          {n < levels.length - 1 && <label className="field">After this level<select value={level.bonus} onChange={(e) => put({ bonus: e.target.value as LaneLevel['bonus'] })}>
            <option value="none">The next level</option><option value="catch">Bonus round: catch 20 things</option><option value="hit">Bonus round: hit 20 targets</option><option value="find">Bonus round: find the odd one out</option><option value="order">Bonus round: remember the order</option></select></label>}
          {n < levels.length - 1 && level.bonus !== 'none' && <label className="field">Name of the bonus round<input value={level.bonus_name} maxLength={24} onChange={(e) => put({ bonus_name: e.target.value })} /></label>}
        </div>
      </>}
    </Levels>
  )
}
