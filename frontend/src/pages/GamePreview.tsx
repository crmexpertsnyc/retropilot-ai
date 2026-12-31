import { useEffect, useRef, useState } from 'react'
import { useLook } from '../services/look'
import type { StudioOverview } from '../services/gameStudio'
import { openDemo, PREVIEWS, still } from '../services/previews'

type Engine = StudioOverview['engines'][number]
const REST = 50 // pictures the end stays before the demo begins again

/** The game itself, playing in a small C64. It is loaded when this appears and stops when it goes away. */
function Demo({ engine }: { engine: Engine }) {
  const { motion } = useLook()
  const [calm] = useState(() => motion === 'less' || window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  const [on, setOn] = useState(!calm)
  const [state, setState] = useState<'loading' | 'plays' | 'failed'>('loading')
  const canvas = useRef<HTMLCanvasElement>(null)
  const wanted = useRef(on)
  useEffect(() => { wanted.current = on }, [on])
  const [asked, setAsked] = useState(on)
  useEffect(() => {
    if (!asked) return
    const stop = new AbortController()
    let next = 0
    openDemo(engine.id, stop.signal).then(({ machine, demo }) => {
      const g = canvas.current?.getContext('2d')
      if (stop.signal.aborted || !g) return
      const image = g.createImageData(g.canvas.width, g.canvas.height), dots = new Uint32Array(image.data.buffer)
      let at = 0, last = performance.now(), owed = 20
      machine.load(demo.moment)
      const tick = (now: number) => {
        if (stop.signal.aborted) return
        owed = wanted.current ? Math.min(owed + now - last, 100) : 0
        last = now
        let drawn = false
        for (; owed >= 20; owed -= 20) {
          if (at === demo.sticks.length + REST) { at = 0; machine.load(demo.moment) }
          if (at < demo.sticks.length) { machine.joystick(demo.port, demo.sticks[at]); machine.frame(demo.end); drawn = true }
          at++
        }
        if (machine.dead) return setState('failed')
        if (drawn) { dots.set(machine.picture); g.putImageData(image, 0, 0); setState('plays') }
        next = requestAnimationFrame(tick)
      }
      next = requestAnimationFrame(tick)
    }).catch(() => { if (!stop.signal.aborted) setState('failed') })
    return () => { stop.abort(); cancelAnimationFrame(next) }
  }, [asked, engine.id])
  const shown = asked && state === 'plays'
  return (
    <figure className="gp-demo">
      <div className="gp-screen">
        <canvas ref={canvas} width={352} height={216} hidden={!shown} role="img" aria-label={`Demo of a ${engine.ask}, playing without sound`} />
        {!shown && <img src={still(engine.id)} width={352} height={216} alt={`Picture of a ${engine.ask}`} />}
      </div>
      <figcaption>
        {state === 'failed' ? <span role="status">The demo could not start here, so this is a picture.</span> : <>
          <span>{shown ? 'A real game from this engine, without sound' : asked ? 'Loading the demo…' : 'Motion is reduced, so the demo waits for you'}</span>
          <button type="button" className="btn btn-sm" onClick={() => { setOn(!on); setAsked(true) }}>{on ? 'Pause demo' : 'Play demo'}</button></>}
      </figcaption>
    </figure>
  )
}

/** What a kind of game is like, before one is made. A studio with several kinds has a button for each. */
export function GamePreview({ name, engines, busy, create, close }: {
  name: string; engines: Engine[]; busy: boolean; create: (engine: string) => void; close: () => void
}) {
  const [picked, setPicked] = useState(engines[0].id)
  const engine = engines.find((e) => e.id === picked) ?? engines[0]
  const about = PREVIEWS[engine.id] ?? { does: engine.summary, features: [], picture: '' }
  const title = useRef<HTMLHeadingElement>(null)
  useEffect(() => { title.current?.focus({ preventScroll: true }); title.current?.closest('section')?.scrollIntoView({ block: 'nearest' }) }, [])
  return (
    <section className="card gs-preview" aria-labelledby="gp-title" onKeyDown={(e) => { if (e.key === 'Escape') { e.stopPropagation(); close() } }}>
      <header className="gp-head">
        <h2 id="gp-title" ref={title} tabIndex={-1}>{engine.name}</h2>
        <button type="button" className="btn btn-sm" aria-label={`Close the preview of ${name}`} onClick={close}>Close</button>
      </header>
      {engines.length > 1 && <div className="gs-tabs" role="group" aria-label={`Kinds of games in ${name}`}>
        {engines.map((e) => <button key={e.id} type="button" className={`btn btn-sm ${e === engine ? 'btn-primary' : ''}`} aria-pressed={e === engine} onClick={() => setPicked(e.id)}>{e.name}</button>)}
      </div>}
      <div className="gp-body">
        <Demo key={engine.id} engine={engine} />
        <div className="gp-text">
          <p className="gp-does">{about.does}</p>
          <ul>{about.features.map((f) => <li key={f}>{f}</li>)}</ul>
          <button type="button" className="btn btn-primary" disabled={busy} onClick={() => create(engine.id)}>{busy ? 'Designing…' : 'Create this type of game'}</button>
          {about.picture && <figure className="gp-still">
            <img src={still(engine.id, true)} width={352} height={216} alt={about.picture} />
            <figcaption>{about.picture}</figcaption>
          </figure>}
        </div>
      </div>
    </section>
  )
}
