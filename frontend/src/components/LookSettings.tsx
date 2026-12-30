import { useState } from 'react'
import type { ReactNode } from 'react'
import { APP_NAME, BROWSER_PLAY } from '../edition'
import { COLORS, HOME_PARTS, MAX_PINS, PLAIN_LOOK, THEMES, setLook, useLook, wears } from '../services/look'
import type { Look } from '../services/look'
import { OPENINGS } from '../opening/draw'
import { OpeningStill, playOpening } from '../opening/Opening'
import { PETS } from '../scene/pet'
import { SAVERS } from '../scene/saver'
import { startSaver } from '../scene/ScreenSaver'
import { Card } from './common'
import { PAGES } from './SideNav'

export function Choice<K extends 'ui' | 'theme' | 'color' | 'size' | 'reading' | 'motion' | 'scenery' | 'lines' | 'pet' | 'clicks' | 'saver' | 'saverKind' | 'openingWhen' | 'openingLength'>({ name, title, note, options }: {
  name: K; title: string; note?: ReactNode; options: [Look[K], string][]
}) {
  const look = useLook()
  return (
    <fieldset className="look-row">
      <legend>{title}</legend>
      <div className="look-choices">{options.map(([value, label]) => (
        <label key={value} className={`look-choice ${look[name] === value ? 'on' : ''}`}>
          <input type="radio" name={`look-${name}`} checked={look[name] === value} onChange={() => setLook({ [name]: value })} />
          {name === 'color' && <i className={`look-swatch look-${value}`} aria-hidden />}{label}</label>))}</div>
      {note && <p className="muted small">{note}</p>}
    </fieldset>
  )
}

/** The new interface or the one from before 0.22. */
export const Interface = () => <Choice name="ui" title="Interface" options={[['new', 'New: 8-bit'], ['legacy', 'Legacy: the old version']]}
  note="Legacy is how RetroPilot looked up to version 0.21. Every page and everything you made stays the same." />

/** Whole looks. The one that is worn is marked until something in it is changed. */
export function Themes() {
  const look = useLook()
  return (
    <fieldset className="look-row"><legend>Theme</legend>
      <div className="look-themes">{THEMES.map((t) => { const on = wears(look, t.set); return (
        <button key={t.id} type="button" className={`look-theme ${on ? 'on' : ''}`} aria-pressed={on} title={t.text} onClick={() => setLook(t.set)}>
          <i className={`look-swatch look-${t.set.color}`} aria-hidden /><strong>{t.name}</strong><span className="muted small">{t.text}</span></button>) })}</div>
    </fieldset>)
}

export const FONTS: [Look['font'], string][] = [
  ['retro', 'Retro (default)'], ['c64', 'C64'], ['arcade', 'Arcade'], ['terminal', 'Terminal'], ['handheld', 'Handheld'], ['typewriter', 'Typewriter'], ['plain', 'Plain'],
]

function OpeningSettings() {
  const look = useLook()
  const [over, setOver] = useState<string | null>(null)
  return (
    <Card title="Opening" actions={look.opening !== 'off' && <button className="btn btn-sm" onClick={() => playOpening(look.opening as 'random')}>Play it now</button>}>
      <p className="muted small">A short film while {APP_NAME} loads. Any key or a tap skips it.</p>
      <fieldset className="look-row">
        <legend>Which one</legend>
        <div className="look-films">{OPENINGS.map((o) => (
          <label key={o.id} className={`look-film ${look.opening === o.id ? 'on' : ''}`} onMouseEnter={() => setOver(o.id)} onMouseLeave={() => setOver(null)}>
            <OpeningStill id={o.id} live={over === o.id || look.opening === o.id} greeting={look.greeting} />
            <span><input type="radio" name="look-opening" checked={look.opening === o.id} onChange={() => setLook({ opening: o.id })} /> <strong>{o.name}</strong></span>
            <span className="muted small">{o.text}</span></label>))}</div>
        <div className="look-choices">{([['random', 'A different one each time'], ['off', 'No opening']] as const).map(([value, label]) => (
          <label key={value} className={`look-choice ${look.opening === value ? 'on' : ''}`}>
            <input type="radio" name="look-opening" checked={look.opening === value} onChange={() => setLook({ opening: value })} />{label}</label>))}</div>
      </fieldset>
      {look.opening !== 'off' && <>
        <Choice name="openingWhen" title="When" options={[['visit', 'When I open the browser tab'], ['day', 'Once a day'], ['always', 'Every time the page loads']]} />
        <Choice name="openingLength" title="How long" options={[['short', 'Short'], ['normal', 'Normal'], ['long', 'Long']]} />
        <label className="field look-start look-row"><span>Your own line in it</span>
          <input value={look.greeting} maxLength={28} placeholder="PRESS PLAY" onChange={(e) => setLook({ greeting: e.target.value })} /></label>
        <label className="toggle look-row"><input type="checkbox" checked={look.openingSound} onChange={(e) => setLook({ openingSound: e.target.checked })} /> Music</label>
        {look.openingSound && <p className="muted small">Most browsers keep a page silent until you have clicked on it, so the music may only play with “Play it now”.</p>}
      </>}
    </Card>
  )
}

/** Settings, Look: every change shows at once and is kept on this device. */
export function LookSettings() {
  const look = useLook(), legacy = look.ui === 'legacy'
  const pages = PAGES.filter((p) => BROWSER_PLAY || !p.browserPlay)
  const flip = (list: string[], x: string) => (list.includes(x) ? list.filter((y) => y !== x) : [...list, x])
  const full = look.pins.length >= MAX_PINS
  return (
    <>
      <Card title="Look" actions={<button className="btn btn-ghost btn-sm" onClick={() => setLook(PLAIN_LOOK)}>Put everything back</button>}>
        <p className="muted small">Changes show at once and are kept on this device. Your phone and your PC can look different.</p>
        <Interface />
        {!legacy && <Themes />}
        {!legacy && <Choice name="theme" title="Light or dark" options={[['dark', 'Dark'], ['light', 'Light'], ['auto', 'Same as this device']]}
          note="The TV page and the emulator stay dark." />}
        {!legacy && <Choice name="color" title="Screen colour" options={COLORS} />}
        <Choice name="size" title="Text size" options={[['small', 'Small'], ['normal', 'Normal'], ['large', 'Large'], ['huge', 'Very large']]} />
        {!legacy && <><fieldset className="look-row">
          <legend>Font</legend>
          <div className="font-list">{FONTS.map(([id, name]) => (
            <label key={id} data-font={id} className={look.font === id ? 'on' : ''}>
              <b>Press play</b><small>Ready for game 64</small>
              <span><input type="radio" name="look-font" checked={look.font === id} onChange={() => setLook({ font: id })} /> {name}</span></label>))}</div>
        </fieldset>
        {look.font !== 'plain' && <Choice name="reading" title="Longer text" options={[['easy', 'Easy to read'], ['same', 'In the same font']]} />}
        <Choice name="scenery" title="Landscape at the top of pages" options={[['moving', 'Moving'], ['still', 'Still'], ['off', 'None']]} />
        <Choice name="lines" title="Monitor lines" options={[['off', 'Off'], ['on', 'On']]} />
        <Choice name="pet" title="Pet in the menu" options={[['off', 'None'], ...PETS]} note="It walks above Settings on a large screen, and sleeps at night. Click it." />
        <Choice name="clicks" title="Button sounds" options={[['off', 'Off'], ['on', 'On']]} /></>}
        <Choice name="motion" title="Movement" options={[['auto', 'Same as this device'], ['less', 'As little as possible']]} />
      </Card>
      {!legacy && <><Card title="Screen saver" actions={<button className="btn btn-sm" onClick={startSaver}>Start it now</button>}>
        <p className="muted small">Any key, a click or the mouse ends it. It does not start while a video plays or a game runs.</p>
        <Choice name="saver" title="When nobody does anything for" options={[['off', 'Never'], ['5', '5 minutes'], ['10', '10 minutes'], ['30', '30 minutes']]} />
        <Choice name="saverKind" title="Which one" options={[['random', 'A different one each time'], ...SAVERS]} />
      </Card>
      <OpeningSettings /></>}
      <Card title="Home and menu">
        <label className="field look-start"><span>Open RetroPilot on</span>
          <select value={look.start} onChange={(e) => setLook({ start: e.target.value })}>
            {pages.filter((p) => !p.needsInput).map((p) => <option key={p.to} value={p.to}>{p.label}</option>)}
            <option value="/welcome">Introduction</option>
          </select></label>
        <fieldset className="look-row">
          <legend>Show on Home</legend>
          <div className="look-checks">{HOME_PARTS.filter(([id]) => !legacy || id !== 'fun').map(([id, label]) => (
            <label key={id} className="toggle"><input type="checkbox" checked={!look.hide.includes(id)} onChange={() => setLook({ hide: flip(look.hide, id) })} /> {label}</label>))}</div>
          <p className="muted small">Parts with nothing to show stay hidden anyway.</p>
        </fieldset>
        {!legacy && <fieldset className="look-row">
          <legend>Always in view in the menu</legend>
          <div className="look-checks">{pages.filter((p) => p.to !== '/' && p.to !== '/settings').map((p) => {
            const on = look.pins.includes(p.to)
            return <label key={p.to} className="toggle"><input type="checkbox" checked={on} disabled={full && !on} onChange={() => setLook({ pins: flip(look.pins, p.to) })} /> {p.label}</label>
          })}</div>
          <p className="muted small">Up to {MAX_PINS}. The other pages stay in their groups. On a phone every page is in the bar at the bottom.</p>
        </fieldset>}
      </Card>
    </>
  )
}
