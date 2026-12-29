import type { ReactNode } from 'react'
import { BROWSER_PLAY } from '../edition'
import { HOME_PARTS, MAX_PINS, PLAIN_LOOK, setLook, useLook } from '../services/look'
import type { Look } from '../services/look'
import { Card } from './common'
import { PAGES } from './SideNav'

function Choice<K extends 'theme' | 'color' | 'size' | 'titles' | 'motion'>({ name, title, note, options }: {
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

/** Settings, Look: every change shows at once and is kept on this device. */
export function LookSettings() {
  const look = useLook()
  const pages = PAGES.filter((p) => BROWSER_PLAY || !p.browserPlay)
  const flip = (list: string[], x: string) => (list.includes(x) ? list.filter((y) => y !== x) : [...list, x])
  const full = look.pins.length >= MAX_PINS
  return (
    <>
      <Card title="Look" actions={<button className="btn btn-ghost btn-sm" onClick={() => setLook(PLAIN_LOOK)}>Put everything back</button>}>
        <p className="muted small">Changes show at once and are kept on this device. Your phone and your PC can look different.</p>
        <Choice name="theme" title="Light or dark" options={[['dark', 'Dark'], ['light', 'Light'], ['auto', 'Same as this device']]}
          note="The TV page and the emulator stay dark." />
        <Choice name="color" title="Screen colour" options={[['blue', 'C64 blue'], ['green', 'Green monitor'], ['amber', 'Amber monitor'], ['red', 'Red']]} />
        <Choice name="size" title="Text size" options={[['small', 'Small'], ['normal', 'Normal'], ['large', 'Large'], ['huge', 'Very large']]} />
        <Choice name="titles" title="Titles" options={[['c64', 'C64 letters'], ['plain', 'Plain letters']]} />
        <Choice name="motion" title="Movement" options={[['auto', 'Same as this device'], ['less', 'As little as possible']]} />
      </Card>
      <Card title="Home and menu">
        <label className="field look-start"><span>Open RetroPilot on</span>
          <select value={look.start} onChange={(e) => setLook({ start: e.target.value })}>
            {pages.filter((p) => !p.needsInput).map((p) => <option key={p.to} value={p.to}>{p.label}</option>)}
            <option value="/welcome">Introduction</option>
          </select></label>
        <fieldset className="look-row">
          <legend>Show on Home</legend>
          <div className="look-checks">{HOME_PARTS.map(([id, label]) => (
            <label key={id} className="toggle"><input type="checkbox" checked={!look.hide.includes(id)} onChange={() => setLook({ hide: flip(look.hide, id) })} /> {label}</label>))}</div>
          <p className="muted small">Parts with nothing to show stay hidden anyway.</p>
        </fieldset>
        <fieldset className="look-row">
          <legend>Always in view in the menu</legend>
          <div className="look-checks">{pages.filter((p) => p.to !== '/' && p.to !== '/settings').map((p) => {
            const on = look.pins.includes(p.to)
            return <label key={p.to} className="toggle"><input type="checkbox" checked={on} disabled={full && !on} onChange={() => setLook({ pins: flip(look.pins, p.to) })} /> {p.label}</label>
          })}</div>
          <p className="muted small">Up to {MAX_PINS}. The other pages stay in their groups. On a phone every page is in the bar at the bottom.</p>
        </fieldset>
      </Card>
    </>
  )
}
