import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { APP_NAME, BROWSER_PLAY } from '../edition'
import { startTour, tourDone } from '../components/Tour'
import { api } from '../services/api'
import { introSeen } from '../services/intro'
import { setLook, useLook } from '../services/look'
import { OPENINGS } from '../opening/draw'
import { OpeningStill, playOpening } from '../opening/Opening'
import './welcome.css'

const LINES = ['PLAY LAST FERRY AT MIDNIGHT', 'PUT DISK 2 IN', 'WHAT ARE THE CONTROLS?', 'GAMES FOR TWO FROM 1986']

const QUESTIONS = [
  ['Do I need a Commodore 64?', 'Not to begin. The arcade, the toy box, the handbook and Game Studio work without one. To play your games on real hardware you need a C64 Ultimate on your home network.'],
  ['Where are my games kept?', 'On your own computer. Nothing is uploaded unless you publish something yourself.'],
  ['Do I need AI?', 'No. Playing, the library and the level editors work without it. AI helps with questions and code, and needs your own key.'],
  ['Can I use it on my phone?', 'Yes. Open the home address of this computer in the phone’s browser, on the same Wi-Fi. Settings, Access shows it.'],
  ['Does it come with commercial games?', 'No. It comes with games made for it, and it plays the ones you own or that are free to download.'],
]

/** Types the example lines one after another, like someone at the C64. Still when movement is off. */
function Typing() {
  const { motion } = useLook()
  const still = motion === 'less' || window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const [at, setAt] = useState({ line: 0, n: 0 })
  useEffect(() => {
    if (still) return
    const text = LINES[at.line]
    const t = window.setTimeout(() => setAt(at.n < text.length ? { ...at, n: at.n + 1 } : { line: (at.line + 1) % LINES.length, n: 0 }), at.n < text.length ? 70 : 2200)
    return () => window.clearTimeout(t)
  }, [at, still])
  return still ? <>{LINES.map((l) => <span key={l}>{l}<br /></span>)}</> : <>{LINES[at.line].slice(0, at.n)}<i className="intro-cursor" /></>
}

/** The introduction: what RetroPilot does and where to begin. First visit, and from Home and Settings after that. */
export function WelcomePage() {
  const navigate = useNavigate()
  const { opening, greeting } = useLook()
  const [ready, setReady] = useState<boolean | null>(null)
  useEffect(() => {
    api.health().then((h) => setReady(!!(h.setupComplete || (h.simulated && h.connected)))).catch(() => setReady(true))
  }, [])
  // The page tells what the tour's first card would, so the tour waits until it is asked for.
  const leave = (to: string) => { introSeen(); tourDone(); navigate(to) }
  const start = ready === false
    ? <button className="btn btn-primary btn-lg" onClick={() => leave('/setup')}>Set it up</button>
    : <button className="btn btn-primary btn-lg" onClick={() => leave('/')}>Open {APP_NAME}</button>
  const light = document.documentElement.dataset.theme === 'light'
  const go = (to: string, label: string) => ready !== false && <Link to={to} onClick={() => { introSeen(); tourDone() }}>{label}</Link>
  return (
    <div className="intro">
      <header className="intro-top">
        <div className="brand-stripes"><i /><i /><i /><i /></div>
        <strong className="brand-name">{APP_NAME}</strong>
        <button className="btn btn-ghost btn-sm" onClick={() => setLook({ theme: light ? 'dark' : 'light' })}>{light ? 'Dark' : 'Light'}</button>
      </header>
      <main>
        <section className="intro-hero">
          <div>
            <h1>Your C64, from any screen at home</h1>
            <p>Play your games, watch the C64 on your phone, and make new games for it. It runs on your own computer.</p>
            <div className="row-actions">{start}
              {ready && <button className="btn btn-lg btn-quiet" onClick={() => { leave('/'); startTour() }}>Show me around</button>}</div>
          </div>
          <div className="intro-screen" aria-hidden><p>READY.<br /><Typing /></p></div>
        </section>

        <section className="intro-row">
          <img src="/intro/ferry.webp" width={960} height={600} alt="Super CRM Brothers: eleven heroes on the Staten Island Ferry, in front of the Statue of Liberty" />
          <div>
            <h2>Play</h2>
            <p>All your C64 games in one library, with covers and saved games. Start one on the real C64 Ultimate{BROWSER_PLAY ? ' or in the browser' : ''}.
              Super CRM Brothers is included, with eleven heroes to choose from.</p>
            {go('/library', 'Open the library')}{' '}
            {ready !== false && <a href="/games/super-crm-brothers/index.html">Play Super CRM Brothers</a>}
          </div>
        </section>

        <section className="intro-row intro-flip">
          <img src="/intro/c64-game.webp" width={768} height={544} alt="The title screen of Last Ferry at Midnight, an adventure for the C64" />
          <div>
            <h2>Make</h2>
            <p>Game Studio builds real C64 games: space shooters, platform games, adventures and more. Draw the characters and the levels,
              then copy the game to your C64 or put it on the web. Last Ferry at Midnight was made with it.</p>
            {go('/game-studio', 'Open Game Studio')}
          </div>
        </section>

        <section>
          <h2>Pass the time</h2>
          <div className="intro-three">
            <div><h3>Arcade</h3><p>Eight small games that run right here, on a computer or a phone. No C64 needed.</p>{go('/arcade', 'Play something')}</div>
            <div><h3>Toy box</h3><p>Make a tune, draw with PETSCII, or write a title in C64 letters. Save what you make.</p>{go('/toys', 'Open the toy box')}</div>
            <div><h3>C64 handbook</h3><p>Commands, keys, colours, file types and history, with a quiz at the end.</p>{go('/handbook', 'Look something up')}</div>
          </div>
        </section>

        <section>
          <h2>Pick your opening</h2>
          <p>A short film plays while the site loads. Click one to see it. Settings, Look has the rest: how often, how long, and your own line in it.</p>
          <div className="look-films intro-films">{OPENINGS.map((o) => (
            <button key={o.id} className={opening === o.id ? 'on' : ''} aria-pressed={opening === o.id} onClick={() => { setLook({ opening: o.id }); playOpening(o.id) }}>
              <OpeningStill id={o.id} live={false} greeting={greeting} /><strong>{o.name}</strong></button>))}
          </div>
          <div className="look-choices">{([['random', 'A different one each time'], ['off', 'No opening']] as const).map(([value, label]) => (
            <button key={value} className={`chip ${opening === value ? 'on' : ''}`} aria-pressed={opening === value} onClick={() => setLook({ opening: value })}>{label}</button>))}</div>
        </section>

        <section className="intro-more">
          <h2>And the rest</h2>
          <dl>
            <div><dt>{go('/stream', 'C64 Screen') || 'C64 Screen'}</dt><dd>See and hear the real C64 on a phone, tablet or TV.</dd></div>
            <div><dt>{go('/jukebox', 'Jukebox') || 'Jukebox'}</dt><dd>C64 music, played by the real sound chip.</dd></div>
            <div><dt>{go('/news', "What's new") || "What's new"}</dt><dd>New games, events, magazines and hardware.</dd></div>
            <div><dt>{go('/files', 'Files') || 'Files'}</dt><dd>Copy games to the C64 and back, and make blank disks.</dd></div>
          </dl>
        </section>

        <section className="intro-ask">
          <h2>Good to know</h2>
          {QUESTIONS.map(([q, a]) => <details key={q}><summary>{q}</summary><p>{a}</p></details>)}
          <div className="row-actions">{start}</div>
        </section>
      </main>
    </div>
  )
}
