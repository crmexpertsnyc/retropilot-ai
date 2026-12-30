import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { Link, useLocation } from 'react-router-dom'
import { APP_NAME } from '../edition'
import { useDialog } from '../hooks/useDialog'
import { useInstall } from '../services/install'
import { COLORS, MAX_PINS, setLook, useLook } from '../services/look'
import { Choice, FONTS, Interface, Themes } from './LookSettings'
import { PixelIcon } from './PixelIcon'
import { PAGES } from './SideNav'

const KEYS: [string, string][] = [
  ['Ctrl K', 'Search: a page, a game, a setting or something to do'], ['/', 'Type a command'], ['?', 'This list'],
  ['Tab', 'Next button'], ['Esc', 'Close what is open'],
]

/** The Look button at the top of every page: the settings people change most, and the page stays in view. */
export function QuickLook() {
  const [open, setOpen] = useState<'look' | 'keys' | null>(null)
  const { pathname } = useLocation()
  const look = useLook(), legacy = look.ui === 'legacy'
  const install = useInstall()
  const close = () => setOpen(null)
  const box = useDialog(!!open, close)
  useEffect(close, [pathname])
  useEffect(() => {
    const show = (e: Event) => setOpen((e as CustomEvent).detail === 'keys' ? 'keys' : 'look')
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== '?' || e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || document.querySelector('[data-dialog]')) return
      // Pages where every key goes to a C64, and anything that is being typed into.
      if (/^\/(emulate|controller|menu|stream|bbs)\b/.test(window.location.pathname)) return
      const el = document.activeElement as HTMLElement | null
      if (el && (el.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT', 'CANVAS'].includes(el.tagName))) return
      setOpen('keys')
    }
    window.addEventListener('open-look', show)
    window.addEventListener('keydown', onKey)
    return () => { window.removeEventListener('open-look', show); window.removeEventListener('keydown', onKey) }
  }, [])

  const page = PAGES.find((p) => p.to === pathname && p.to !== '/' && p.to !== '/settings')
  const pinned = !!page && look.pins.includes(page.to)
  return (
    <>
      <button className="btn btn-ghost btn-sm" aria-label="Look" aria-haspopup="dialog" aria-expanded={open === 'look'} onClick={() => setOpen('look')} title="New or old version, font, light or dark, colour, text size">
        <PixelIcon name="sliders" size={14} /><span className="hide-sm">Look</span></button>
      {open && createPortal(
        <div className="quick-back" onClick={close}>
          <div ref={box} className="modal quick" role="dialog" aria-modal aria-label={open === 'keys' ? 'Keyboard' : 'Look'} onClick={(e) => e.stopPropagation()}>
            <header className="quick-head"><h2>{open === 'keys' ? 'Keyboard' : 'Look'}</h2><button className="btn btn-sm" onClick={close}>Close</button></header>
            {open === 'keys' ? <dl className="quick-keys">{KEYS.map(([k, what]) => <div key={k}><dt><kbd>{k}</kbd></dt><dd>{what}</dd></div>)}</dl> : <>
              <Interface />
              {!legacy && <><Themes />
              <Choice name="theme" title="Light or dark" options={[['dark', 'Dark'], ['light', 'Light'], ['auto', 'Automatic']]} />
              <fieldset className="look-row"><legend>Font</legend>
                <div className="look-choices quick-fonts">{FONTS.map(([id, name]) => (
                  <label key={id} data-font={id} className={`look-choice ${look.font === id ? 'on' : ''}`}>
                    <input type="radio" name="quick-font" checked={look.font === id} onChange={() => setLook({ font: id })} />{name.replace(' (default)', '')}</label>))}</div></fieldset>
              <Choice name="color" title="Screen colour" options={COLORS} /></>}
              <Choice name="size" title="Text size" options={[['small', 'Small'], ['normal', 'Normal'], ['large', 'Large'], ['huge', 'Very large']]} />
              {!legacy && <Choice name="scenery" title="Landscape" options={[['moving', 'Moving'], ['still', 'Still'], ['off', 'None']]} />}
              {page && !legacy && <label className="toggle look-row"><input type="checkbox" checked={pinned} disabled={!pinned && look.pins.length >= MAX_PINS}
                onChange={() => setLook({ pins: pinned ? look.pins.filter((p) => p !== page.to) : [...look.pins, page.to] })} /> Keep “{page.label}” at the top of the menu</label>}
              <div className="row-actions">
                {install && <button className="btn btn-primary btn-sm" onClick={() => void install()}>Install {APP_NAME} as an app</button>}
                <Link className="btn btn-sm" to="/settings#look" onClick={close}>All look settings</Link>
                <button className="btn btn-sm hide-sm" onClick={() => setOpen('keys')}>Keyboard</button>
              </div></>}
          </div>
        </div>, document.body)}
    </>
  )
}
