import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { BuildFiles } from '../components/BuildFiles'
import { Card, Empty, Modal, Spinner } from '../components/common'
import { errorMessage } from '../services/api'
import { gameStudio } from '../services/gameStudio'
import type { GameProject, StudioOverview } from '../services/gameStudio'
import { GAMES, pageOf } from '../services/webGame'
import './gameStudio.css'

/** A browser game and the game for the real C64 that belongs to it: start it there, or take it along as a file. */
export function OnC64Page() {
  const { id = '' } = useParams(), game = GAMES.find((g) => g.id === id), c64 = game?.c64
  const [studio, setStudio] = useState<StudioOverview | { enabled: false } | null>(null)
  const [made, setMade] = useState<GameProject | null>(null)
  const [busy, setBusy] = useState(''), [problem, setProblem] = useState(''), [ask, setAsk] = useState(false)
  const load = () => gameStudio.overview().then(setStudio).catch((e) => setProblem(errorMessage(e)))
  useEffect(() => { void load() }, [])
  if (!game || !c64) return <Empty>There is no C64 version of this game.</Empty>
  const build = made?.builds.find((b) => b.ok && b.version === made.version), ran = build?.hardware[build.hardware.length - 1]
  const on = studio?.enabled ? studio.device : null
  /** Builds it the first time; after that the same build is opened again. */
  const ready = async () => {
    const g = made ?? await gameStudio.example(c64.example), b = g.builds.find((x) => x.ok && x.version === g.version)
    setMade(g)
    if (!b) throw new Error('The game could not be built.')
    return [g.id, b.id] as const
  }
  const run = async (what: string, work: () => Promise<unknown>) => {
    setBusy(what); setProblem('')
    try { await work() } catch (e) { setProblem(errorMessage(e)) } finally { setBusy('') }
  }
  return <div className="page">
    <div className="page-head"><h1>{game.title} on your C64</h1><a className="btn" href={pageOf(id)}>Back to the browser game</a></div>
    {problem && <div className="banner banner-bad" role="alert">{problem}</div>}
    <Card title={c64.title}>
      <p>{c64.about}</p>
      <p className="muted small">{c64.differs}</p>
      {!studio && !problem && <Spinner />}
      {studio && !studio.enabled && <p role="alert">Game Studio is switched off, and this game comes with it. Set GAME_STUDIO_ENABLED=true in the .env file and start RetroPilot again.</p>}
      {studio?.enabled && <>
        <section className="gs-step"><h3>Start it now</h3>
          <div className="row-actions">
            <button className="btn btn-primary" disabled={!!busy || !on?.connected} onClick={() => setAsk(true)}>{busy === 'start' ? 'Starting…' : on?.simulated ? 'Start on the simulated C64' : 'Start on my C64'}</button>
            {!on?.connected && <Link className="btn" to="/devices">Connect my C64 Ultimate</Link>}
            <button className="btn btn-ghost" disabled={!!busy} onClick={() => run('look', load)}>Check the connection again</button>
          </div>
          <p>{!on?.connected ? 'RetroPilot has no connection to a C64 at the moment. Switch it on, in the same network as this computer.'
            : on.simulated ? 'RetroPilot is connected to its simulated C64, not to a real one. Choose yours under Devices to play on it.'
              : 'Joystick in port 2. The game goes over the network, no USB stick is needed.'}</p>
          {ran && <p role="status">{ran.simulated ? 'Started on the simulated C64. That proves nothing about a real one.'
            : ran.verified ? `It runs on ${ran.product || 'the C64'}. Have fun!` : `It was not seen running on the C64. ${ran.why}`}</p>}
        </section>
        <section className="gs-step"><h3>Or with a USB stick</h3>
          {!build ? <div className="row-actions"><button className="btn" disabled={!!busy} onClick={() => run('files', ready)}>{busy === 'files' ? 'Building…' : 'Get the files'}</button></div> : <>
            <div className="row-actions">
              <a className="btn" href={gameStudio.as(made!.id, build.id, 'd64')} download>Disk (D64)</a>
              <a className="btn" href={gameStudio.as(made!.id, build.id, 'prg')} download>Program (PRG)</a>
            </div>
            <BuildFiles game={made!.id} build={build.id} title={c64.title} />
          </>}
          <ol>
            <li>Save the disk file on a USB stick and put the stick into the C64 Ultimate.</li>
            <li>On the C64, open the Ultimate&rsquo;s menu, find the stick, and choose the file.</li>
            <li>Choose <strong>Run Disk</strong>, or <strong>Run</strong> for the program file. Plug a joystick into port 2.</li>
          </ol>
          <p className="muted small">With the disk, high scores are saved. With the program file, they last until you switch the C64 off.</p>
        </section>
        {made && <p><Link to={`/game-studio?game=${made.id}`}>Change this game in Game Studio</Link></p>}
      </>}
    </Card>
    <Modal open={ask} title={`Start ${c64.title}?`} onClose={() => setAsk(false)} footer={<>
      <button className="btn" onClick={() => setAsk(false)}>Cancel</button>
      <button className="btn btn-primary" onClick={() => { setAsk(false); void run('start', async () => setMade(await gameStudio.hardware(...await ready()))) }}>Start</button></>}>
      <p>What runs on the C64 now is stopped. Anything not saved there is lost.</p>
    </Modal>
  </div>
}
