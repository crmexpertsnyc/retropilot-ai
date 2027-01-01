import { DiskBar } from '../components/Disks'
import { BROWSER_PLAY } from '../edition'
import { useEffect, useState } from 'react'
import { JumpBack } from '../components/JumpBack'
import { GettingStarted } from '../components/GettingStarted'
import { useLegacy, useLook } from '../services/look'
import { SomethingToDo } from '../handbook/Quiz'
import { Tiles } from '../scene/Tiles'
import { HomeHub } from '../components/HomeHub'
import { FirmwareNotice } from '../components/FirmwareNotice'
import { useNavigate } from 'react-router-dom'
import { CommandBar } from '../components/CommandBar'
import { ActivityFeed, Card, LaunchProgress, Modal, Stat } from '../components/common'
import { CoverArt } from '../components/CoverArt'
import { ForYou } from '../components/ForYou'
import { YourWeek } from '../components/YourWeek'
import { BROWSER_TIP, C64_TIP, canPlayInBrowser } from '../components/PlayChoice'
import { useToast } from '../components/Toasts'
import { useLive } from '../hooks/useLive'
import { api, errorMessage } from '../services/api'
import type { Game } from '../shared/types'

export function Dashboard() {
  const { status, audit, job, session } = useLive()
  const toast = useToast()
  const { hide } = useLook()
  const legacy = useLegacy()
  const navigate = useNavigate()
  const [ai, setAi] = useState<{ provider: string; model: string; configured: boolean; local: boolean } | null>(null)
  const [recent, setRecent] = useState<Game[]>([])
  const [modal, setModal] = useState<'power' | 'disk' | 'play' | null>(null)
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    api.ai().then(setAi).catch(() => {})
    api.library({ recent: true, limit: 8 }).then((r) => setRecent(r.items)).catch(() => {})
  }, [job?.status])

  const [target, setTarget] = useState<'c64' | 'browser'>('c64')      // what was chosen; see `where`
  useEffect(() => { if (BROWSER_PLAY && status && !status.connected) setTarget('browser') }, [status?.connected]) // eslint-disable-line react-hooks/exhaustive-deps
  const act = async (label: string, fn: () => Promise<unknown>) => {
    try {
      await fn()
      toast(label, 'ok')
    } catch (e) {
      toast(errorMessage(e), 'error')
    }
  }

  const toggleMenu = () => act(menuOpen ? 'Menu closed' : 'Menu opened', async () => {
    const r = await api.menu(menuOpen ? 'close' : 'open')
    setMenuOpen(!menuOpen)
    if (r?.note) toast(r.note, 'info')
  })

  const cur = session ?? status?.session
  const drives = (status?.drives ?? []).filter((d) => d.id.length === 1)
  const caps = status?.capabilities
  const connected = !!status?.connected
  const where = connected || !BROWSER_PLAY ? target : 'browser'      // the C64 is off: only the browser can play

  const sign = (s: string) => legacy && <span className="cbtn-icon" aria-hidden>{s}</span>
  const playing = (cur?.title || job || legacy) && <Card title="Now playing" className="home-now">
          {cur?.title && (
            <div className="now">
              <div className="now-title">{cur.title}</div>
              <div className="muted">{cur.format?.toUpperCase()}{cur.diskCount > 1 ? ` · disk ${cur.currentDisk} of ${cur.diskCount}` : ''}</div>
              <DiskBar />
              {cur.gameId && <button className="btn btn-ghost" onClick={() => navigate(`/games/${cur.gameId}`)}>Details →</button>}
            </div>
          )}
          {!cur?.title && !job && <div className="muted">Nothing launched yet. Try “Play Bruce Lee”.</div>}
          <LaunchProgress job={job} />
        </Card>
  const played = (recent.length > 0 || legacy) && <Card title="Recently played" actions={<button className="btn btn-ghost" onClick={() => navigate('/library')}>Library →</button>}>
          {!recent.length && <div className="muted">No games played yet.</div>}
          <div className="shelf">
            {recent.map((g) => (
              <button key={g.id} className="shelf-item" onClick={() => navigate(`/games/${g.id}`)}>
                <CoverArt game={g} />
                <span>{g.title}{g.year && <span className="muted"> {g.year}</span>}</span>
              </button>
            ))}
          </div>
      </Card>
  const machine = <Card title="Machine">
          <div className="stats">
            <Stat label="Status" value={connected ? 'Connected' : status?.configured ? 'Offline' : 'Not set up'} />
            <Stat label="Hostname" value={status?.info?.hostname || status?.host} />
            <Stat label="Product" value={status?.info?.product} />
            <Stat label="Firmware" value={status?.info?.firmwareVersion} hint={status?.apiVersion ? `REST API ${status.apiVersion}` : undefined} />
            <Stat label="FPGA / Core" value={[status?.info?.fpgaVersion, status?.info?.coreVersion].filter(Boolean).join(' / ') || undefined} />
            <Stat label="AI model" value={ai?.configured ? ai.model : 'None (rules only)'} hint={ai?.configured ? `${ai.provider}${ai.local ? ' · local' : ''}` : undefined} />
          </div>
        </Card>
  const drivesAndInput = <Card title="Drives & input">
          <ul className="drive-list">
            {drives.map((d) => (
              <li key={d.id}>
                <span className={`drive-led ${d.enabled ? (d.mounted ? 'on' : 'idle') : 'off'}`} />
                <strong>Drive {d.id.toUpperCase()}</strong> <span className="muted">#{d.busId} · {d.type}</span>
                <div className="drive-image">{d.enabled ? (d.imageFile || 'empty') : 'off'}</div>
              </li>
            ))}
            {!drives.length && <li className="muted">No drive information.</li>}
          </ul>
          <div className="stats">
            <Stat label="Input mode" value={status?.inputMode} hint={status?.inputMode === 'legacy' ? (status?.input?.joystickVia === 'bridge' ? 'keyboard buffer · joystick via bridge' : 'keyboard buffer only · no joystick') : undefined} />
            <Stat label="Joystick port" value={status?.input?.joystickPort} hint={status?.input?.joystickVia === 'bridge' ? 'joystick bridge' : status?.input?.joystickSupported ? 'REST joystick' : 'not available'} />
            <Stat label="Held inputs" value={status?.input?.held.length ?? 0} />
          </div>
        </Card>
  const actions = <Card title="Recent actions" actions={<button className="btn btn-ghost" onClick={() => navigate('/troubleshooting')}>All →</button>}>
          <ActivityFeed entries={audit} />
        </Card>

  return (
    <div className="page dashboard">
      <FirmwareNotice />
      {!status?.configured && status && (
        <div className="banner banner-warn">
          No C64 Ultimate configured. <button className="link" onClick={() => navigate('/setup')}>Run the setup wizard</button>
        </div>
      )}
      {status?.configured && !connected && (
        <div className="banner banner-bad">
          <span title={status.lastError ?? undefined}>{status.problem ?? `Can’t reach the C64 Ultimate: ${status.lastError}.`}</span> Playing in the browser works without it.{' '}
          <button className="link" onClick={() => act('Reconnected', api.reconnect)}>Retry</button>
        </div>
      )}

      <CommandBar context={{ menuOpen }} />

      {!hide.includes('keys') && <div className="console-buttons">
        <button className="cbtn cbtn-play" onClick={() => setModal('play')} disabled={!connected && !BROWSER_PLAY}>
          {sign('▶')}Play
        </button>
        <button className="cbtn cbtn-reset" onClick={() => act('C64 reset', api.reset)} disabled={!connected}>
          {sign('⟲')}Reset
        </button>
        <button className="cbtn cbtn-menu" onClick={toggleMenu} disabled={!connected}>
          {sign('☰')}Menu
        </button>
        <button className="cbtn cbtn-disk" onClick={() => setModal('disk')} disabled={!connected}>
          {sign('◉')}Disk
        </button>
        {(status?.inputMode === 'rest' || !!status?.input?.joystickSupported) && <button className="cbtn cbtn-joy" onClick={() => navigate('/controller')} disabled={!connected}>
          {sign('✥')}Joystick
        </button>}
        {status?.inputMode === 'rest' && <button className="cbtn cbtn-kbd" onClick={() => navigate('/controller#keyboard')} disabled={!connected}>
          {sign('⌨')}Keyboard
        </button>}
        <button className="cbtn cbtn-display" onClick={() => navigate('/stream')} disabled={!connected}>
          {sign('▣')}Screen
        </button>
        <button className="cbtn cbtn-power" onClick={() => setModal('power')} disabled={!connected || !caps?.usable.machinePowerOff}>
          {sign('⏻')}Power
        </button>
      </div>}
      {!legacy && <>
        {!hide.includes('fun') && <Tiles />}
        <JumpBack />
        <GettingStarted played={recent.length > 0} />
        {playing}
        {played}
        {!hide.includes('fun') && <SomethingToDo />}
      </>}

      <HomeHub />
      {!hide.includes('foryou') && <ForYou />}
      {!hide.includes('yourweek') && <YourWeek />}

      {!hide.includes('machine') && (legacy ? <>
        <div className="grid-3">{machine}{playing}{drivesAndInput}</div>
        <div className="grid-2">{played}{actions}</div>
      </> : <details className="home-machine">
        <summary>Machine, drives and recent actions</summary>
        <div className="grid-2">{machine}{drivesAndInput}</div>
        {actions}
      </details>)}

      <Modal open={modal === 'power'} title="Power off the C64 Ultimate?" onClose={() => setModal(null)} footer={
        <>
          <button className="btn" onClick={() => setModal(null)}>Cancel</button>
          <button className="btn btn-danger" onClick={() => { setModal(null); act('Power off sent', api.powerOff) }}>Power off</button>
        </>
      }>
        <p>This sends <code>PUT /v1/machine:poweroff</code>. You will need physical access to turn it back on.</p>
      </Modal>

      <Modal open={modal === 'disk'} title="Disk" onClose={() => setModal(null)}>
        {cur?.diskCount ? (
          <>
            <p>{cur.title} — {cur.diskCount} disk{cur.diskCount > 1 ? 's' : ''}</p>
            <DiskBar big />
          </>
        ) : <p className="muted">No disk game is active. Start one from the library.</p>}
        <hr />
        <div className="row-actions">
          {drives.filter((d) => d.mounted).map((d) => (
            <button key={d.id} className="btn" onClick={() => act(`Drive ${d.id.toUpperCase()} ejected`, () => api.driveAction(d.id, 'remove'))}>
              Eject drive {d.id.toUpperCase()}
            </button>
          ))}
        </div>
      </Modal>

      <Modal open={modal === 'play'} title="Play" onClose={() => setModal(null)}>
        <div className="seg play-target" role="radiogroup" aria-label="Where to play">
          <button role="radio" aria-checked={where === 'c64'} className={`seg-btn ${where === 'c64' ? 'on' : ''}`}
            disabled={!status?.connected} title={C64_TIP} onClick={() => setTarget('c64')}>On my C64</button>
          {BROWSER_PLAY && <button role="radio" aria-checked={where === 'browser'} className={`seg-btn ${where === 'browser' ? 'on' : ''}`}
            title={BROWSER_TIP} onClick={() => setTarget('browser')}>In browser</button>}
        </div>
        {recent.length ? (
          <div className="shelf">
            {recent.map((g) => (
              <button key={g.id} className="shelf-item" disabled={where === 'browser' && !canPlayInBrowser(g.format, g.category)}
                onClick={() => {
                  setModal(null)
                  if (where === 'browser') navigate(`/emulate/${g.id}`)
                  else act(`Loading ${g.title} on your C64`, async () => { await api.play(g.id); navigate('/stream') })
                }}>
                <CoverArt game={g} />
                <span>{g.title}</span>
              </button>
            ))}
          </div>
        ) : <p className="muted">No recent games.</p>}
        <div className="row-actions"><button className="btn btn-primary" onClick={() => navigate('/library')}>Browse library</button></div>
      </Modal>
    </div>
  )
}
