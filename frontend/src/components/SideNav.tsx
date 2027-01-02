import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { PixelPet } from '../scene/PixelPet'
import { PixelIcon } from './PixelIcon'
import type { PixelName } from './PixelIcon'
import { useDialog } from '../hooks/useDialog'
import { useAppUpdate } from '../services/appUpdate'
import { useLegacy, useLook } from '../services/look'

export const ICONS: Record<string, PixelName> = {
  '/': 'home',
  '/settings': 'sliders',
  '/library': 'books',
  '/arcade': 'cabinet',
  '/on-this-pc': 'folder',
  '/tidy': 'tidy',
  '/catalog': 'lens',
  '/amiga-games': 'disk',
  '/downloads': 'down',
  '/sync': 'sync',
  '/emulate': 'play',
  '/playlists': 'list',
  '/compatibility': 'check',
  '/gallery': 'picture',
  '/stream': 'screen',
  '/controller': 'joystick',
  '/jukebox': 'note',
  '/menu': 'more',
  '/stick': 'stick',
  '/files': 'disk',
  '/devices': 'keyboard',
  '/troubleshooting': 'question',
  '/news': 'star',
  '/handbook': 'book',
  '/store': 'bag',
  '/directory': 'world',
  '/events': 'calendar',
  '/magazines': 'page',
  '/bbs': 'phone',
  '/studio': 'code',
  '/game-studio': 'brush',
  '/toys': 'blocks',
  '/collection': 'trophy',
  '/shop': 'parts',
  '/repair': 'wrench',
}
interface Item { to: string; label: string; hint?: string; needsInput?: boolean; also?: string[] }
interface Group { id: string; label: string; items: Item[] }

const HOME: Item = { to: '/', label: 'Home', hint: "What's playing, your C64 and quick play" }
const SETTINGS: Item = { to: '/settings', label: 'Settings' }
const GROUPS: Group[] = [
  { id: 'play', label: 'More games', items: [
    { to: '/library', label: 'Library', hint: 'Your games', also: ['/games'] },
    { to: '/arcade', label: 'Arcade', hint: 'Small games to play right here' },
    { to: '/on-this-pc', label: 'Games on this PC', hint: 'Find folders with C64 games and add the ones you want' },
    { to: '/tidy', label: 'Tidy my games', hint: 'See what is in your folders: copies, versions, gaps' },
    { to: '/catalog', label: 'Find games', hint: 'The online catalog', also: ['/assembly64'] },
    { to: '/amiga-games', label: 'Amiga games', hint: 'Amiga games to add, buy or look at' },
    { to: '/downloads', label: 'Auto downloads', hint: 'Wish list and rules: new games come to your library by themselves' },
    { to: '/sync', label: 'Library sync', hint: 'Share one library between two copies of RetroPilot at home' },
    { to: '/emulate', label: 'Browser Play', hint: 'Play in the emulator, anywhere' },
    { to: '/playlists', label: 'Playlists', hint: 'Game nights' },
    { to: '/compatibility', label: 'Compatibility', hint: "What worked and what didn't, and sharing it" },
    { to: '/gallery', label: 'Gallery', hint: 'Screenshots & recordings' },
  ] },
  { id: 'c64', label: 'My C64 Ultimate', items: [
    { to: '/stream', label: 'C64 Screen', hint: 'Live picture + AI assist' },
    { to: '/controller', label: 'Controller', needsInput: true },
    { to: '/jukebox', label: 'Jukebox', hint: 'SID music on the real chip' },
    { to: '/menu', label: 'Ultimate Menu', hint: "The C64 Ultimate's own menu" },
    { to: '/stick', label: 'On my C64', hint: "See what is on the USB stick in your C64 or on your TeensyROM, and which of it is in your app" },
    { to: '/files', label: 'Files', hint: 'Copy games to the C64, blank disks, transfers' },
    { to: '/devices', label: 'Devices', hint: 'Machines, drives, capabilities, hardware settings' },
    { to: '/troubleshooting', label: 'Troubleshooting' },
  ] },
  { id: 'discover', label: 'Discover', items: [
    { to: '/news', label: "What's new", hint: 'News, releases, videos, new hardware' },
    { to: '/handbook', label: 'C64 handbook', hint: 'BASIC commands, keys, colours, history, quiz' },
    { to: '/store', label: 'Game Store', hint: 'Buy new C64 and Amiga games from publishers worldwide' },
    { to: '/directory', label: 'Web directory', hint: 'Sites, communities and archives; load popular titles' },
    { to: '/events', label: 'Events' },
    { to: '/magazines', label: 'Magazines' },
    { to: '/bbs', label: 'BBS', hint: 'Bulletin boards over telnet' },
  ] },
  { id: 'hobby', label: 'Workshop', items: [
    { to: '/studio', label: 'Byte School', hint: 'Learn BASIC and assembly in 30 days, write your own programs (was AI Studio)' },
    { to: '/game-studio', label: 'Game Studio', hint: 'Describe a C64 game, build it, test it, pack it' },
    { to: '/toys', label: 'Toy box', hint: 'Tune maker, PETSCII drawing, titles, maze' },
    { to: '/collection', label: 'Collection' },
    { to: '/shop', label: 'Hardware' },
    { to: '/repair', label: 'Repair' },
  ] },
]

/** Every page of the menu, for the Ctrl+K list. */
export const PAGES: Item[] = [HOME, ...GROUPS.flatMap((g) => g.items), SETTINGS]

const KEY = 'c64.navOpen'
/** The old version (Settings, Look): all groups open, with its signs and names. What you fold is remembered where it was then. */
const OLD_KEY = 'c64.navCollapsed'
const GROUP_SIGNS: Record<string, string> = { play: '🎮', c64: '📺', discover: '🌐', hobby: '🧰' }
const OLD_NAMES: Record<string, string> = { play: 'Play', hobby: 'Hobby' }
const stored = (key: string): string[] => { try { const got = JSON.parse(localStorage.getItem(key) || '[]'); return Array.isArray(got) ? got : [] } catch { return [] } }
const matches = (item: Item, path: string) =>
  [item.to, ...(item.also ?? [])].some((p) => p !== '/' && (path === p || path.startsWith(p + '/')))

/**
 * The console's navigation: Home, the pages chosen in Settings, Look (`pins`), then four groups: More games · My C64 Ultimate · Discover · Workshop.
 * Desktop: a sidebar; groups start folded (what you open is remembered, and the current page's group is open).
 * Phones: a bottom bar — Home · Play · C64 · Discover · More — each opening its group as a sheet.
 */
export function SideNav({ online, canInput, fresh }: { online: boolean; canInput: boolean; fresh: number }) {
  const { pathname } = useLocation()
  const { pins } = useLook()
  const legacy = useLegacy()
  const version = useAppUpdate().st?.version
  const groups = GROUPS.map((g) => ({ ...g, items: g.items.filter((i) => !i.needsInput || canInput) }))
  const here = (all: boolean) => groups.find((g) => g.items.some((i) => (all || !pins.includes(i.to)) && matches(i, pathname)))?.id ?? null
  const current = here(false)
  const [opened, setOpened] = useState(() => stored(KEY))
  useEffect(() => { try { localStorage.setItem(KEY, JSON.stringify(opened)) } catch { /* private mode */ } }, [opened])
  const [folded, setFolded] = useState(() => stored(OLD_KEY))
  const fold = (id: string) => {
    const next = folded.includes(id) ? folded.filter((x) => x !== id) : [...folded, id]
    setFolded(next)
    try { localStorage.setItem(OLD_KEY, JSON.stringify(next)) } catch { /* private mode */ }
  }
  const [sheet, setSheet] = useState<string | null>(null)
  useEffect(() => setSheet(null), [pathname])

  const toggle = (id: string) => setOpened((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c, id]))
  const badge = (n: number) => n > 0 && <span className="nav-badge" aria-label={`${n} new`}>{n > 99 ? '99+' : n}</span>
  const link = (i: Item, groupId?: string) => (
    <NavLink key={i.to} to={i.to} data-area={groupId ?? (i.to === '/settings' ? 'c64' : 'home')} end={i.to === '/'} title={groupId === 'c64' && !online ? `${i.hint ?? i.label} — your C64 is offline` : i.hint}
      className={({ isActive }) => `nav-link ${isActive || matches(i, pathname) ? 'active' : ''} ${groupId === 'c64' && !online ? 'nav-dim' : ''}`}>
      <PixelIcon name={ICONS[i.to] ?? 'star'} old={i.to === '/controller' ? '✥' : undefined} size={18} /><span className="nav-label">{i.label}</span>
      {i.to === '/news' && badge(fresh)}
    </NavLink>
  )
  const heading = (g: Group, open: boolean) => (
    <button className="nav-head" onClick={() => (legacy ? fold(g.id) : toggle(g.id))} aria-expanded={open} title={open ? 'Fold this group' : 'Show this group'}>
      {legacy && <span aria-hidden>{GROUP_SIGNS[g.id]}</span>}<span className="nav-head-label">{legacy ? OLD_NAMES[g.id] ?? g.label : g.label}</span>
      {g.id === 'c64' && <span className={`nav-dot ${online ? 'on' : ''}`} title={online ? 'C64 online' : 'C64 offline'} />}
      {g.id === 'discover' && !open && badge(fresh)}
      <span className="nav-caret" aria-hidden>{legacy ? (open ? '▾' : '▸') : open ? '−' : '+'}</span>
    </button>
  )

  // phones: four group tabs; Hobby and Settings share "More"
  const tabs = [
    { id: 'play', label: 'Play', icon: 'joystick', groups: ['play'] },
    { id: 'c64', label: 'C64', icon: 'screen', groups: ['c64'] },
    { id: 'discover', label: 'Discover', icon: 'world', groups: ['discover'] },
    { id: 'more', label: 'More', icon: 'more', groups: ['hobby'] },
  ] as const
  const onSettings = pathname.startsWith('/settings')
  const sheetTab = tabs.find((t) => t.id === sheet)
  const sheetBox = useDialog(!!sheetTab, () => setSheet(null))

  return (
    <>
      <nav className="nav-desktop" aria-label="Main">
        {link(HOME)}
        {!legacy && groups.flatMap((g) => g.items.filter((i) => pins.includes(i.to)).map((i) => link(i, g.id)))}
        {groups.filter((g) => legacy || g.items.some((i) => !pins.includes(i.to))).map((g) => {
          const open = legacy ? g.id === here(true) || !folded.includes(g.id) : g.id === current || opened.includes(g.id)
          return (
            <div key={g.id} data-area={g.id} className={`nav-section ${open ? 'open' : ''}`}>
              {heading(g, open)}
              {open && <div className="nav-items">{g.items.filter((i) => legacy || !pins.includes(i.to)).map((i) => link(i, g.id))}</div>}
            </div>
          )
        })}
        <div className="nav-bottom">{!legacy && <PixelPet />}{link(SETTINGS)}
          {version && <Link className="nav-version" to="/settings#updates-app">Version {version}</Link>}</div>
      </nav>

      <nav className="nav-mobile" aria-label="Main">
        <NavLink to="/" end className={({ isActive }) => `nav-tab ${isActive ? 'active' : ''}`}>
          <PixelIcon name="home" size={20} /><span>Home</span>
        </NavLink>
        {tabs.map((t) => {
          const active = (t.groups as readonly string[]).includes(here(true) ?? '') || (t.id === 'more' && onSettings)
          return (
            <button key={t.id} className={`nav-tab ${active ? 'active' : ''} ${sheet === t.id ? 'open' : ''}`}
              onClick={() => setSheet(sheet === t.id ? null : t.id)} aria-expanded={sheet === t.id}>
              <PixelIcon name={t.icon} old={GROUP_SIGNS[t.id]} size={20} /><span>{t.label}</span>
              {t.id === 'c64' && <span className={`nav-dot ${online ? 'on' : ''}`} />}
              {t.id === 'discover' && badge(fresh)}
            </button>
          )
        })}
      </nav>
      {sheetTab && (
        <div className="nav-sheet-backdrop" onClick={() => setSheet(null)}>
          <div ref={sheetBox} className="nav-sheet" onClick={(e) => e.stopPropagation()} role="dialog" aria-label={sheetTab.label}>
            {groups.filter((g) => (sheetTab.groups as readonly string[]).includes(g.id)).map((g) => (
              <div key={g.id}>
                <div className="nav-sheet-head">{g.label}{g.id === 'c64' && <span className="muted small"> · {online ? 'online' : 'offline'}</span>}</div>
                {g.items.map((i) => link(i, g.id))}
              </div>
            ))}
            {sheetTab.id === 'more' && link(SETTINGS)}
          </div>
        </div>
      )}
    </>
  )
}
