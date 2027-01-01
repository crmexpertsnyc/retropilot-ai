import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { beep } from './beep'
import { onC64 } from '../services/webGame'
import { GAMES, H, INK, NO_PAD, W, text } from './games'
import type { Game, Pad, World } from './games'
import { keep, kept } from './kept'
import type { Kept } from './kept'
import { dailyOf, dayOf, medalOf, nextMedal, played, seeded } from './medals'
import { MedalSign, Still } from './Still'
import { TodaysGame, days } from './Today'
import './arcade.css'

const DIRS: Record<string, keyof Pad> = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', ' ': 'fire', Enter: 'fire' }

/** One game on its screen: 60 steps a second, whatever the display does. */
function Cabinet({ game, best, quiet, onOver }: { game: Game; best: number; quiet: boolean; onOver: (score: number) => void }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const pad = useRef<Pad>({ ...NO_PAD })
  const [phase, setPhase] = useState<'ready' | 'play' | 'pause' | 'over'>('ready')
  const [score, setScore] = useState(0)
  const world = useRef<World | null>(null)
  const done = useRef(onOver)
  const ended = useRef(0)
  const cabinet = useRef<HTMLDivElement>(null)
  const loud = useRef(!quiet)
  useEffect(() => { done.current = onOver; loud.current = !quiet })
  const start = useCallback(() => {
    if (!world.current || world.current.over) world.current = game.make()
    pad.current = { ...NO_PAD }
    setPhase('play')
    canvas.current?.focus({ preventScroll: true })
    // On a phone the buttons under the screen have to be in view too.
    cabinet.current?.scrollIntoView({ block: 'center' })
  }, [game])
  const press = (name: keyof Pad, on: boolean) => {
    if (name === 'key') return
    if (name === 'fire' && on && !pad.current.fire) pad.current.hit = true
    pad.current[name as 'fire'] = on
  }

  useEffect(() => {
    const g = canvas.current?.getContext('2d')
    if (!g) return
    let frame = 0, last = 0, owed = 0
    const show = () => { g.imageSmoothingEnabled = false; (world.current ?? game.make()).draw(g) }
    void document.fonts.load('8px unscii8').finally(show)
    if (phase !== 'play') return
    const run = (now: number) => {
      const w = world.current!
      owed = Math.min(100, owed + (last ? now - last : 0)); last = now
      while (owed >= 1000 / 60 && !w.over) {
        owed -= 1000 / 60
        const sound = w.step(pad.current)
        pad.current.hit = false; pad.current.key = ''
        if (sound && loud.current) beep(sound)
      }
      show()
      if (w.over) { text(g, 'GAME OVER', 124, 92, 0); text(g, 'GAME OVER', 123, 91, 1); ended.current = now; setScore(w.score); setPhase('over'); done.current(w.score); return }
      frame = requestAnimationFrame(run)
    }
    frame = requestAnimationFrame(run)
    const pause = () => setPhase((p) => (p === 'play' ? 'pause' : p))
    const hidden = () => { if (document.hidden) pause() }
    window.addEventListener('blur', pause); document.addEventListener('visibilitychange', hidden)
    return () => { cancelAnimationFrame(frame); window.removeEventListener('blur', pause); document.removeEventListener('visibilitychange', hidden) }
  }, [phase, game])

  const onKey = (e: React.KeyboardEvent, down: boolean) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return
    if (down && e.key === 'Escape') { setPhase((p) => (p === 'play' ? 'pause' : p)); return }
    const name = DIRS[e.key]
    if (phase !== 'play') { if (down && name === 'fire') { e.preventDefault(); if (!e.repeat && e.timeStamp - ended.current > 700) start() } return }
    if (game.typing && /^[a-z]$/i.test(e.key)) { e.preventDefault(); if (down) pad.current.key = e.key.toUpperCase(); return }
    if (name) { e.preventDefault(); if (!e.repeat) press(name, down) }
  }
  const touch = (name: keyof Pad) => ({
    onPointerDown: (e: React.PointerEvent) => { e.preventDefault(); e.currentTarget.setPointerCapture(e.pointerId); press(name, true) },
    onPointerUp: () => press(name, false), onPointerCancel: () => press(name, false), onContextMenu: (e: React.MouseEvent) => e.preventDefault(),
  })
  const word = { ready: 'Start', pause: 'Go on', over: 'Again', play: '' }[phase]
  return (
    <div className="cabinet" ref={cabinet}>
      <div className="cabinet-screen">
        <canvas ref={canvas} width={W} height={H} tabIndex={0} role="application" aria-label={`${game.name}. ${game.text} ${game.keys}.`} onKeyDown={(e) => onKey(e, true)} onKeyUp={(e) => onKey(e, false)}
          onPointerDown={() => { if (phase === 'play' && !game.typing) press('fire', true) }} onPointerUp={() => press('fire', false)} />
        {phase !== 'play' && <div className="cabinet-over" style={{ color: INK[1] }}>
          <strong>{phase === 'over' ? `${score} ${score === 1 ? 'point' : 'points'}${score > 0 && score >= best ? ', your best' : ''}` : phase === 'pause' ? 'Paused' : game.name}</strong>
          <button className="btn btn-primary btn-lg" onClick={start}>{word}</button>
          <span>{game.keys}</span></div>}
      </div>
      {!game.typing && <div className="cabinet-pad" aria-hidden>
        <div>{(['left', 'up', 'down', 'right'] as const).map((d) => <button key={d} tabIndex={-1} className={`pad-${d}`} {...touch(d)}>{{ left: '←', up: '↑', down: '↓', right: '→' }[d]}</button>)}</div>
        <button tabIndex={-1} className="pad-fire" {...touch('fire')}>Fire</button></div>}
      <p className="sr-only" role="status">{phase === 'over' ? `Game over. ${score} points.` : ''}</p>
    </div>
  )
}

const named = (m: string) => m[0].toUpperCase() + m.slice(1)

export function ArcadePage() {
  const [params, setParams] = useSearchParams()
  const [mine, setMine] = useState(kept)
  const daily = params.has('daily'), [day] = useState(dayOf), today = dailyOf(day)
  const found = GAMES.find((g) => g.id === (daily ? today.id : params.get('game')))
  // The same course for everybody today, also when you try again.
  const game = useMemo(() => (found && daily ? { ...found, make: () => found.make(seeded(today.seed)) } : found), [found, daily, today.seed])
  const save = (k: Kept) => { setMine(k); keep(k) }
  const over = (score: number) => { if (game) save({ ...mine, best: { ...mine.best, [game.id]: Math.max(score, mine.best[game.id] ?? 0) }, daily: daily ? played(mine.daily, day, score) : mine.daily }) }
  const best = game ? mine.best[game.id] ?? 0 : 0, medal = game && medalOf(game.id, best), next = game && nextMedal(game.id, best), won = mine.daily.won === day
  return (
    <div className="page arcade">
      <div className="page-head">
        <h1>{game ? game.name : 'Arcade'}</h1>
        <label className="toggle"><input type="checkbox" checked={!mine.quiet} onChange={(e) => save({ ...mine, quiet: !e.target.checked })} /> Sound</label>
        {game && <button className="btn" onClick={() => setParams({})}>All games</button>}
      </div>
      {game ? <>
        {daily ? <p>Game of the day. {won ? `Goal reached: ${mine.daily.best} points${mine.daily.streak > 1 ? `, ${days(mine.daily.streak)}` : ''}.` : `Reach ${today.goal} points. Try as often as you like.`}</p>
          : <p className="muted">{game.text}{best ? ` Your best: ${best}.` : ''}</p>}
        <Cabinet key={`${game.id}${daily}`} game={game} best={best} quiet={mine.quiet} onOver={over} />
        <p className="arcade-medal">{medal && <MedalSign medal={medal} />}{next ? `${named(next.medal)} at ${next.at} points.` : 'Gold. Nothing left to win here.'}</p>
      </> : <>
        <p className="muted">Small games of our own, right here in the browser. No C64 needed. Your best scores stay on this device.</p>
        <TodaysGame />
        <a className="arcade-big" href="/games/super-crm-brothers/index.html">
          <img src="/intro/ferry.webp" width={960} height={600} alt="" />
          <span><strong>Super CRM Brothers</strong> The big one: twelve heroes, New York, and a story. Opens on its own page.</span></a>
        <p><Link className="btn" to={onC64('super-crm-brothers')}>Play it on my C64 Ultimate</Link></p>
        <div className="arcade-list">{GAMES.map((g) => { const m = medalOf(g.id, mine.best[g.id] ?? 0); return (
          <Link key={g.id} to={`?game=${g.id}`} className="arcade-game"><Still game={g} /><strong>{g.name}{m && <> <MedalSign medal={m} /></>}</strong>
            <span className="muted small">{g.text}{mine.best[g.id] ? ` Best: ${mine.best[g.id]}` : ''}</span></Link>) })}</div>
        <p className="muted small">Want to make one? <Link to="/game-studio">Game Studio</Link> builds games for the real C64.</p>
      </>}
    </div>
  )
}
