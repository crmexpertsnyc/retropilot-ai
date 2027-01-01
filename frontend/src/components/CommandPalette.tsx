import { useEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { useLocation, useNavigate } from 'react-router-dom'
import { BROWSER_PLAY } from '../edition'
import { useDialog } from '../hooks/useDialog'
import { useLive } from '../hooks/useLive'
import { api, errorMessage } from '../services/api'
import { rank } from '../services/focus'
import { COLORS, THEMES, look, setLook } from '../services/look'
import type { Look } from '../services/look'
import { GAMES } from '../arcade/games'
import { startSaver } from '../scene/ScreenSaver'
import { FONTS } from './LookSettings'
import { recent } from '../services/recent'
import { SECTIONS } from '../services/settingsSections'
import type { Game } from '../shared/types'
import { PAGES } from './SideNav'
import { useToast } from './Toasts'

interface Entry { id: string; label: string; hint?: string; kind: string; run: () => void }

/** Ctrl+K: go to a page, start a game, or say what to do. It uses the same commands as the bar on Home. */
export function CommandPalette({ canInput }: { canInput: boolean }) {
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState('')
  const [at, setAt] = useState(0)
  const [games, setGames] = useState<Game[]>([])
  const [answer, setAnswer] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  const box = useDialog(open, () => setOpen(false))
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const { status, session, job } = useLive()
  const toast = useToast()
  const here = Number(pathname.match(/^\/games\/(\d+)/)?.[1]) || undefined

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setOpen((v) => !v)
      }
    }
    const show = () => setOpen(true)
    window.addEventListener('keydown', onKey)
    window.addEventListener('open-palette', show)
    return () => { window.removeEventListener('keydown', onKey); window.removeEventListener('open-palette', show) }
  }, [])
  useEffect(() => { if (open) { setQ(''); setAt(0); setAnswer(null); input.current?.focus() } }, [open])
  useEffect(() => {
    if (!open || q.trim().length < 2) { setGames([]); return }
    const t = window.setTimeout(() => api.library({ q: q.trim(), limit: 6 }).then((r) => setGames(r.items)).catch(() => setGames([])), 180)
    return () => window.clearTimeout(t)
  }, [q, open])

  const entries = useMemo<Entry[]>(() => {
    const go = (to: string) => () => { setOpen(false); navigate(to) }
    const wear = (change: Partial<Look>) => () => { setOpen(false); setLook({ ui: 'new', ...change }) }
    // After this dialog has closed, so that the next one gets the keyboard.
    const show = (which: string) => () => { setOpen(false); window.setTimeout(() => window.dispatchEvent(new CustomEvent('open-look', { detail: which }))) }
    const say = (text: string) => async () => {
      setBusy(true)
      setAnswer(null)
      try {
        const r = await api.command(text, { selectedGameId: here ?? session?.gameId ?? undefined })
        if (r.needsConfirmation || r.message.length > 90 || !r.ok) { setAnswer(r.message); return }
        setOpen(false)
        toast(r.message, 'ok')
        if (r.data?.navigate) navigate(r.data.navigate)
        else if (r.data?.job) navigate('/stream')
      } catch (e) { setAnswer(errorMessage(e)) } finally { setBusy(false) }
    }
    const game = here ?? session?.gameId ?? undefined
    const actions: Entry[] = []
    const add = (id: string, label: string, hint: string, run: () => void) => actions.push({ id, label, hint, run, kind: 'Action' })
    if (job?.status === 'running') add('stop-start', 'Stop the start', `${job.title}: nothing more is sent to the C64`, say('stop the start'))
    if (status?.connected && (session?.diskCount ?? 0) > 1) {
      add('next', 'Insert the next disk', session?.title ?? '', say('next disk'))
      add('previous', 'Insert the previous disk', session?.title ?? '', say('previous disk'))
    }
    if (game) {
      add('controls', 'Show the controls', 'joystick port, keys, pause', say('show the controls'))
      add('fix', 'Fix a problem with this game', 'black screen, no sound, disk trouble', go(`/troubleshooting?game=${game}`))
    }
    add('fixes', 'Known fixes', 'games that had a problem', say('known fixes'))
    if (status?.connected) add('release', 'Release all keys and joysticks', '', say('release all'))
    add('lucky', 'Surprise me', 'a random arcade game', go(`/arcade?game=${GAMES[Math.floor(Math.random() * GAMES.length)].id}`))
    add('crm-c64', 'Play Super CRM Brothers on my C64', 'CRM Quest: Pipeline Run', go('/play-on-c64/super-crm-brothers'))
    add('look', 'Change the look', 'font, light or dark, colour, text size', show('look'))
    add('daily', 'Game of the day', 'arcade', go('/arcade?daily=1'))
    if (look().ui !== 'legacy') add('saver', 'Start the screen saver', 'any key ends it', () => { setOpen(false); window.setTimeout(startSaver) })
    add('keys', 'Keyboard shortcuts', '', show('keys'))
    const pages: Entry[] = PAGES.filter((p) => (!p.needsInput || canInput) && (BROWSER_PLAY || !p.browserPlay))
      .map((p) => ({ id: p.to, label: p.label, hint: p.hint, kind: 'Page', run: go(p.to) }))
    const settings: Entry[] = q.trim() ? SECTIONS.map((x) => ({ id: `set-${x.id}`, label: `Settings: ${x.label}`, hint: x.hint, kind: 'Setting', run: go(`/settings#${x.id}`) })) : []
    // Only when something is typed: these would crowd the short list.
    const more: Entry[] = !q.trim() ? [] : [
      { id: 'ui-legacy', label: 'Legacy interface: the old version', hint: 'old look, before 0.22, classic', kind: 'Look', run: wear({ ui: 'legacy' }) },
      { id: 'ui-new', label: 'New interface: 8-bit', hint: 'look', kind: 'Look', run: wear({ ui: 'new' }) },
      ...FONTS.map(([id, name]) => ({ id: `font-${id}`, label: `Font: ${name.replace(' (default)', '')}`, hint: 'letters of the whole app', kind: 'Look', run: wear({ font: id }) })),
      ...(['dark', 'light', 'auto'] as const).map((theme) => ({ id: `theme-${theme}`, label: { dark: 'Dark mode', light: 'Light mode', auto: 'Light or dark like this device' }[theme], hint: 'look', kind: 'Look', run: wear({ theme }) })),
      ...THEMES.map((t) => ({ id: `wear-${t.id}`, label: `Theme: ${t.name}`, hint: t.text, kind: 'Look', run: wear(t.set) })),
      ...COLORS.map(([color, name]) => ({ id: `color-${color}`, label: `Screen colour: ${name}`, hint: 'look', kind: 'Look', run: wear({ color }) })),
      ...GAMES.map((g) => ({ id: `arcade-${g.id}`, label: g.name, hint: `Arcade: ${g.text}`, kind: 'Arcade', run: go(`/arcade?game=${g.id}`) })),
    ]
    const found = [...actions, ...pages, ...settings, ...more].map((e) => ({ e, score: rank(q, e.label, e.hint) })).filter((x) => x.score > 0)
      .sort((a, b) => b.score - a.score).map((x) => x.e)
    const mine: Entry[] = games.map((g) => ({ id: `g${g.id}`, label: g.title, hint: [g.publisher, g.year].filter(Boolean).join(', '), kind: 'Game', run: go(`/games/${g.id}`) }))
    const typed: Entry[] = q.trim() ? [{ id: 'say', label: `Do: ${q.trim()}`, hint: 'as a command or a question', kind: 'Say', run: say(q.trim()) }] : []
    if (!q.trim()) {
      const before = recent().flatMap((to) => pages.filter((p) => p.id === to && to !== pathname)).slice(0, 4).map((p) => ({ ...p, kind: 'Recent' }))
      return [...before, ...found.filter((e) => !before.some((b) => b.id === e.id))].slice(0, 18)
    }
    return [...found.slice(0, 7), ...mine, ...typed]
  }, [q, games, here, session, status, job, canInput, navigate, toast, pathname])
  const now = Math.min(at, entries.length - 1)
  useEffect(() => { document.getElementById(`palette-${now}`)?.scrollIntoView({ block: 'nearest' }) }, [now])

  if (!open) return null
  return createPortal(
    <div className="modal-backdrop palette-back" onClick={() => setOpen(false)}>
      <div ref={box} className="modal palette" role="dialog" aria-modal aria-label="Go to or do" onClick={(e) => e.stopPropagation()}>
        <input ref={input} value={q} maxLength={200} placeholder="Page, game or action" aria-label="Page, game or action" role="combobox" aria-expanded
          aria-controls="palette-list" aria-activedescendant={entries.length ? `palette-${now}` : undefined} autoComplete="off"
          onChange={(e) => { setQ(e.target.value); setAt(0) }}
          onKeyDown={(e) => {
            if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
              e.preventDefault()
              setAt((now + (e.key === 'ArrowDown' ? 1 : entries.length - 1)) % Math.max(1, entries.length))
            } else if (e.key === 'Enter' && entries[now]) { e.preventDefault(); entries[now].run() }
          }} />
        <div role="status">{busy ? <p className="muted">Working…</p> : answer && <p className="palette-answer">{answer}</p>}</div>
        <ul id="palette-list" role="listbox" aria-label="Results">{entries.map((e, i) => (
          <li key={e.id} id={`palette-${i}`} role="option" aria-selected={i === now} className={i === now ? 'on' : ''}
            onMouseMove={() => i !== now && setAt(i)} onClick={e.run}>
            <span><strong>{e.label}</strong>{e.hint && <span className="muted small"> {e.hint}</span>}</span><span className="tag">{e.kind}</span></li>))}</ul>
      </div>
    </div>, document.body)
}
