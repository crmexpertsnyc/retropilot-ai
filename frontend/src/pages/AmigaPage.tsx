import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { BrowserPlaySetup } from '../components/BrowserPlaySetup'
import { Spinner } from '../components/common'
import { Thumbs } from '../components/Thumbs'
import { useToast } from '../components/Toasts'
import { BROWSER_PLAY } from '../edition'
import { MACHINE_NAMES, amigaDisks, dropRom, keepRom, keepSetup, loadSetup, ownRom, pack, playerUrl, romOfSave, romProblem, saveCore, unpack } from '../services/amiga'
import type { AmigaSetup } from '../services/amiga'
import { api, errorMessage, get } from '../services/api'
import type { SaveInfo } from '../services/api'
import { currentProfile } from '../services/profile'
import { EmulatorPage } from './EmulatorPage'

interface Info { id: number; title: string; platform?: string; files: { name: string; format: string; disk: number; url: string; label?: string | null; role?: string | null }[] }
type Player = {
  ready: boolean; disks: string[]; insert(i: number, drive?: number): boolean; eject(drive?: number): void
  reset(): void; save(): Uint8Array; picture(): Promise<Blob | null>; restore(d: Uint8Array): void; resumeWith(d: Uint8Array): void
  type(on: boolean): void; mouse(on: boolean): void; port(p: number): void; fast(on: boolean): void; volume(v: number): void; focus(): void
}
type Save = SaveInfo & { core?: string }

/** Opens the player that fits the game: Amiga disks have their own. */
export function PlayPage() {
  const { id } = useParams()
  const [info, setInfo] = useState<Info | 'other' | null>(null)
  useEffect(() => {
    setInfo(null)
    api.emulatorFiles(Number(id)).then((r) => setInfo((r as Info).platform === 'amiga' ? r as Info : 'other')).catch(() => setInfo('other'))
  }, [id])
  if (!info) return <div className="center"><Spinner /></div>
  if (info === 'other') return BROWSER_PLAY ? <EmulatorPage /> : <BrowserPlaySetup />
  return <AmigaGate key={info.id} info={info} />
}

function AmigaGate({ info }: { info: Info }) {
  const [added, setAdded] = useState<boolean | null>(null)
  useEffect(() => { get<{ added: boolean }>('/api/browser-play/amiga').then((s) => setAdded(s.added)).catch(() => setAdded(false)) }, [])
  if (added === null) return <div className="center"><Spinner /></div>
  return added ? <AmigaPage info={info} /> : <BrowserPlaySetup amiga onAdded={() => setAdded(true)} />
}

function AmigaPage({ info }: { info: Info }) {
  const id = info.id
  const navigate = useNavigate()
  const toast = useToast()
  const box = useRef<HTMLDivElement>(null)
  const frame = useRef<HTMLIFrameElement>(null)
  const [setup, setSetup] = useState<AmigaSetup>(() => loadSetup(id))
  const [nonce, setNonce] = useState(0)
  const [started, setStarted] = useState(false)
  const [inserted, setInserted] = useState<(number | null)[]>([null, null])
  const [typing, setTyping] = useState(false)
  const [mouse, setMouse] = useState(false)
  const [volume, setVolume] = useState(0.7)
  const [panel, setPanel] = useState(false)
  const [save, setSave] = useState<Save | null>(null)
  const [asked, setAsked] = useState(false)
  const [saving, setSaving] = useState(false)
  const [kick, setKick] = useState<string | null>(null)
  const began = useRef(0)
  const resume = useRef<Uint8Array | null>(null)
  const disks = useMemo(() => amigaDisks(info.files), [info])
  const player = () => (frame.current?.contentWindow as (Window & { amiga?: Player }) | null)?.amiga
  const focusGame = () => { frame.current?.focus(); player()?.focus() }

  useEffect(() => {
    api.saveInfo(id).then(setSave).catch(() => setSave({ exists: false }))
    ownRom().then((r) => setKick(r?.name ?? null)).catch(() => {})
    api.handoffToBrowser().catch(() => {})                 // the C64 is off or not there: nothing to stop
  }, [id])

  const change = (more: Partial<AmigaSetup>) => { const s = { ...setup, ...more }; setSetup(s); keepSetup(id, s) }
  const restart = (more: Partial<AmigaSetup>) => { change(more); setStarted(false); setInserted([null, null]); setNonce((n) => n + 1) }

  const flush = useCallback(() => {
    if (!began.current) return
    const minutes = (Date.now() - began.current) / 60000
    began.current = 0
    if (minutes < 0.5) return
    const body = JSON.stringify({ kind: 'session', gameId: id, minutes: Math.min(minutes, 24 * 60) })
    navigator.sendBeacon(`/api/taste/event?profile=${currentProfile()}`, new Blob([body], { type: 'application/json' }))
  }, [id])
  useEffect(() => {
    window.addEventListener('pagehide', flush)
    return () => { window.removeEventListener('pagehide', flush); flush() }
  }, [flush])

  const keep = async (kind: 'auto' | 'manual') => {
    const p = player()
    if (!p?.ready) throw new Error('Start the game first.')
    const data = await pack(p.save())
    const picture = await p.picture()
    const head = { 'X-C64-Source': 'ui', 'X-C64-Profile': currentProfile() }
    const r = await fetch(`/api/games/${id}/save`, { method: 'PUT', body: data as BodyInit, headers: { ...head, 'Content-Type': 'application/octet-stream', 'X-Save-Core': saveCore(setup.rom), 'X-Save-Kind': kind, 'X-Save-Device': deviceName() } })
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || 'The game could not be saved.')
    if (picture) await fetch(`/api/games/${id}/save/thumb`, { method: 'PUT', body: picture, headers: { ...head, 'Content-Type': 'image/png' } }).catch(() => {})
  }
  const saveNow = async () => {
    setSaving(true)
    try { await keep('manual'); setSave(await api.saveInfo(id)); setAsked(true); toast('💾 Saved. Continue on any device with ⟲ Resume.', 'ok') } catch (e) { toast(errorMessage(e), 'error') } finally { setSaving(false); focusGame() }
  }
  const goOn = async () => {
    try {
      const r = await fetch(`/api/games/${id}/save?profile=${currentProfile()}`, { headers: { 'X-C64-Profile': currentProfile() } })
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || 'The save could not be opened.')
      const data = await unpack(new Uint8Array(await r.arrayBuffer()))
      const rom = romOfSave(save?.core)
      if (rom === 'own' && !kick) throw new Error('This save was made with your own Kickstart. Choose that file under Settings here first.')
      setAsked(true)
      if (rom !== setup.rom) { resume.current = data; restart({ rom }); toast('Press Start to continue where you left off.', 'info'); return }
      if (player()?.ready) player()!.restore(data)
      else { player()?.resumeWith(data); toast('Press Start to continue where you left off.', 'info') }
    } catch (e) { toast(errorMessage(e), 'error') }
    focusGame()
  }
  const leave = async () => {
    flush()
    if (started) { try { await Promise.race([keep('auto'), new Promise((r) => setTimeout(r, 6000))]) } catch { /* leave anyway */ } }
    navigate(`/games/${id}`)
  }

  useEffect(() => {
    const hear = (e: MessageEvent) => {
      if (e.origin !== location.origin || e.source !== frame.current?.contentWindow || !e.data?.amiga) return
      const d = e.data
      if (d.amiga === 'loaded' && resume.current) { player()?.resumeWith(resume.current); resume.current = null }
      if (d.amiga === 'started') {
        setStarted(true); setAsked(true); began.current = Date.now(); focusGame()
        player()?.type(typing); player()?.mouse(mouse)
        api.tasteEvent('play_browser', id).catch(() => {})
      }
      if (d.amiga === 'disk') setInserted([...d.inserted])
      if (d.amiga === 'gamepad') toast('🎮 Controller ready', 'ok')
      if (d.amiga === 'leave') void leave()
      if (d.amiga === 'mouse' && d.held) toast('The game has your mouse. Press Esc to get it back.', 'info')
    }
    window.addEventListener('message', hear)
    return () => window.removeEventListener('message', hear)
  })

  const chooseRom = async (file?: File) => {
    if (!file) return
    try {
      const data = new Uint8Array(await file.arrayBuffer())
      const bad = romProblem(data)
      if (bad) throw new Error(bad)
      await keepRom({ name: file.name.slice(0, 80), data })
      setKick(file.name.slice(0, 80)); restart({ rom: 'own' })
      toast('Your Kickstart is kept in this browser only. Press Start.', 'ok')
    } catch (e) { toast(errorMessage(e), 'error') }
  }
  const forgetRom = async () => {
    try { await dropRom(); setKick(null); if (setup.rom === 'own') restart({ rom: 'aros' }) } catch (e) { toast(errorMessage(e), 'error') }
  }
  // the player's address stays the same while it runs; only a restart makes a new one
  const src = useMemo(() => playerUrl(setup, disks, volume), [nonce, disks]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="emu-page" ref={box}>
      <header className="emu-bar">
        <button className="btn btn-ghost btn-sm" onClick={() => void leave()} title="Saves and goes back (Shift+Esc)">← Leave</button>
        <strong className="emu-title">{info.title}</strong>
        <span className="tag">Amiga</span>
        <Thumbs title={info.title} gameId={id} />
        {disks.length > 1 && [0, 1].map((drive) => (
          <select key={drive} className="emu-port" aria-label={`Disk in drive ${drive + 1}`} disabled={!started} value={inserted[drive] ?? ''}
            title="Change the disk when the game asks for another one"
            onChange={(e) => { if (e.target.value === '') player()?.eject(drive); else player()?.insert(Number(e.target.value), drive); focusGame() }}>
            <option value="">Drive {drive + 1}: empty</option>
            {disks.map((d, i) => <option key={d.url} value={i}>Drive {drive + 1}: {d.label}</option>)}
          </select>
        ))}
        <div className="seg" role="group" aria-label="What the keyboard does">
          <button className={`seg-btn ${!typing ? 'on' : ''}`} onClick={() => { setTyping(false); player()?.type(false); focusGame() }} title="Arrow keys are the joystick, Space is fire">🎮 Play</button>
          <button className={`seg-btn ${typing ? 'on' : ''}`} onClick={() => { setTyping(true); player()?.type(true); focusGame() }} title="Every key types on the Amiga">⌨ Type</button>
        </div>
        <button className={`btn btn-sm ${mouse ? 'btn-primary' : 'btn-ghost'}`} aria-pressed={mouse} title="Then click the picture to use your mouse in the game. Esc gives it back."
          onClick={() => { setMouse(!mouse); player()?.mouse(!mouse); if (!mouse) toast('Click the picture to use your mouse in the game.', 'info'); focusGame() }}>🖱 Mouse</button>
        <button className="btn btn-ghost btn-sm" disabled={!started || saving} onClick={() => void saveNow()}>{saving ? '💾 Saving…' : '💾 Save'}</button>
        {save?.exists && asked && <button className="btn btn-ghost btn-sm" onClick={() => void goOn()} title="Go back to your last save">⟲ Resume</button>}
        <button className={`btn btn-sm ${panel ? 'btn-primary' : 'btn-ghost'}`} onClick={() => setPanel(!panel)}>⚙ Settings</button>
        <button className="btn btn-ghost btn-sm" onClick={() => { void box.current?.requestFullscreen?.().catch(() => {}); focusGame() }}>⛶ Full screen</button>
      </header>
      {panel && (
        <div className="emu-keys amiga-settings" role="dialog" aria-label="Amiga settings">
          <label className="field"><span>Sound volume</span>
            <input type="range" min={0} max={1} step={0.05} value={volume} onChange={(e) => { setVolume(Number(e.target.value)); player()?.volume(Number(e.target.value)) }} /></label>
          <label className="field"><span>Joystick port</span>
            <select value={setup.port} onChange={(e) => { const p = Number(e.target.value) as 1 | 2; change({ port: p }); player()?.port(p) }}>
              <option value={2}>Port 2 (most games)</option><option value={1}>Port 1</option></select></label>
          <label className="toggle small"><input type="checkbox" checked={setup.fast} onChange={(e) => { change({ fast: e.target.checked }); player()?.fast(e.target.checked) }} /> Load disks at full speed</label>
          <p className="muted small">These start the Amiga again:</p>
          <label className="field"><span>Machine</span>
            <select value={setup.machine} onChange={(e) => restart({ machine: e.target.value as AmigaSetup['machine'] })}>
              {Object.entries(MACHINE_NAMES).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
          <label className="field"><span>Picture</span>
            <select value={setup.video} onChange={(e) => restart({ video: e.target.value as AmigaSetup['video'] })}>
              <option value="pal">PAL (Europe, 50 pictures a second)</option><option value="ntsc">NTSC (America, 60 pictures a second)</option></select></label>
          <label className="field"><span>System</span>
            <select value={setup.rom} onChange={(e) => restart({ rom: e.target.value as AmigaSetup['rom'] })}>
              <option value="aros">AROS (free, built in)</option><option value="own" disabled={!kick}>{kick ? `My Kickstart: ${kick}` : 'My own Kickstart: none chosen yet'}</option></select></label>
          <p className="muted small">Some games only work with Commodore's own Kickstart. If you have one, choose the file: it stays in this browser and is never uploaded.</p>
          <div className="row-actions">
            <label className="btn btn-sm">Choose a Kickstart file<input type="file" hidden accept=".rom,.bin" onChange={(e) => { void chooseRom(e.target.files?.[0]); e.target.value = '' }} /></label>
            {kick && <button className="btn btn-ghost btn-sm" onClick={() => void forgetRom()}>Remove my Kickstart</button>}
          </div>
          <div className="row-actions">
            <button className="btn btn-sm" disabled={!started} onClick={() => { player()?.reset(); setPanel(false); focusGame() }}>Restart the Amiga</button>
            <button className="btn btn-sm" onClick={() => { setPanel(false); focusGame() }}>Close</button>
          </div>
          <p className="muted small">vAmiga (GPL) and AROS (APL), free programs by their authors.</p>
        </div>
      )}
      {save?.exists && !asked && !started && (
        <div className="emu-resume" role="dialog" aria-label="Resume your game">
          {save.hasThumb && <img src={`/api/games/${id}/save/thumb?t=${save.savedAt}&profile=${currentProfile()}`} alt="" />}
          <div>
            <strong>Continue where you left off?</strong>
            {save.fits === false && <p className="small error-text">This save was made with other files of this game, so it can't be used here.</p>}
            <div className="row-actions">
              <button className="btn btn-primary" disabled={save.fits === false} onClick={() => void goOn()}>⟲ Resume</button>
              <button className="btn" onClick={() => { setAsked(true); focusGame() }}>Start fresh</button>
            </div>
          </div>
        </div>
      )}
      <div className="emu-help muted small">
        {typing ? 'Every key types on the Amiga.' : 'Arrow keys move, Space or right Ctrl fires.'} A controller works by itself. Shift+Esc leaves the game.
      </div>
      <iframe ref={frame} key={nonce} className="emu-frame" title={`${info.title} (Amiga emulator)`} src={src}
        allow="autoplay; fullscreen; gamepad" allowFullScreen />
    </div>
  )
}

function deviceName(): string {
  const ua = navigator.userAgent
  return /iPad/.test(ua) ? 'iPad' : /iPhone/.test(ua) ? 'iPhone' : /Android/.test(ua) ? 'Android' : /Windows/.test(ua) ? 'Windows PC' : /Mac/.test(ua) ? 'Mac' : 'computer'
}
