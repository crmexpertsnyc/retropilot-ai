import { useSyncExternalStore } from 'react'

/**
 * How RetroPilot looks on this device: Settings, Look. Kept in this browser, so a phone can be dark while the PC is
 * light. index.html puts it on the page before the first picture is drawn (window.applyLook).
 */
export interface Look {
  theme: 'dark' | 'light' | 'auto'
  color: 'blue' | 'green' | 'amber' | 'red'
  size: 'small' | 'normal' | 'large' | 'huge'
  /** The lettering: src/fonts.css. */
  font: 'retro' | 'c64' | 'arcade' | 'terminal' | 'handheld' | 'typewriter' | 'plain'
  /** Longer text: letters made for reading, or the font above. */
  reading: 'easy' | 'same'
  motion: 'auto' | 'less'
  /** The page RetroPilot opens on. */
  start: string
  /** Pages always in view in the menu. */
  pins: string[]
  /** Parts of Home that are switched off. */
  hide: string[]
  /** The landscape at the top of the pages. */
  scenery: 'moving' | 'still' | 'off'
  /** Dark lines over the picture, like an old monitor. */
  lines: 'off' | 'on'
  /** The film while RetroPilot loads. */
  opening: 'random' | 'boot' | 'demo' | 'harbor' | 'tape' | 'disk' | 'tv' | 'flight' | 'level' | 'off'
  openingWhen: 'visit' | 'day' | 'always'
  openingLength: 'short' | 'normal' | 'long'
  openingSound: boolean
  /** Your own line in it. */
  greeting: string
}

export const PLAIN_LOOK: Look = {
  theme: 'dark', color: 'blue', size: 'normal', font: 'retro', reading: 'easy', motion: 'auto', start: '/', pins: ['/library', '/stream', '/game-studio'], hide: [],
  scenery: 'moving', lines: 'off', opening: 'random', openingWhen: 'visit', openingLength: 'normal', openingSound: false, greeting: '',
}
export const HOME_PARTS: [string, string][] = [
  ['keys', 'Row of buttons'], ['fun', 'Picture buttons and question of the day'], ['moment', "Today's C64 moment"], ['week', 'This week in C64'], ['events', 'Coming up'],
  ['foryou', 'For you'], ['yourweek', 'Your week'], ['achievements', 'Achievements'], ['hardware', 'New hardware'], ['machine', 'Machine and drives'],
]
export const MAX_PINS = 8

const KEY = 'c64.look'
export const CHOICES = {
  theme: ['dark', 'light', 'auto'], color: ['blue', 'green', 'amber', 'red'], size: ['small', 'normal', 'large', 'huge'],
  font: ['retro', 'c64', 'arcade', 'terminal', 'handheld', 'typewriter', 'plain'], reading: ['easy', 'same'], motion: ['auto', 'less'],
  scenery: ['moving', 'still', 'off'], lines: ['off', 'on'], opening: ['random', 'boot', 'demo', 'harbor', 'tape', 'disk', 'tv', 'flight', 'level', 'off'], openingWhen: ['visit', 'day', 'always'], openingLength: ['short', 'normal', 'long'],
}
const paths = (v: unknown): string[] | null =>
  Array.isArray(v) ? [...new Set(v.filter((x): x is string => typeof x === 'string'))] : null

/** What was stored, with anything unknown or broken put back to how it comes. */
export function readLook(text: string | null): Look {
  let raw: Record<string, unknown> = {}
  try { const got = JSON.parse(text || '{}'); if (got && typeof got === 'object') raw = got } catch { /* broken: start over */ }
  const look = { ...PLAIN_LOOK } as Look & Record<string, unknown>
  for (const [k, allowed] of Object.entries(CHOICES)) if (allowed.includes(raw[k] as string)) look[k] = raw[k]
  // Before 0.25 there was only a switch for plain titles.
  if (raw.font === undefined && raw.titles === 'plain') look.font = 'plain'
  // One slash first: a page of this app, never another address.
  if (typeof raw.start === 'string' && /^\/(?![/\\])/.test(raw.start)) look.start = raw.start
  look.pins = paths(raw.pins)?.slice(0, MAX_PINS) ?? PLAIN_LOOK.pins
  look.hide = paths(raw.hide) ?? []
  look.openingSound = raw.openingSound === true
  look.greeting = typeof raw.greeting === 'string' ? raw.greeting.slice(0, 28) : ''
  return look
}

const stored = () => { try { return localStorage.getItem(KEY) } catch { return null } }
let now = readLook(typeof localStorage === 'undefined' ? null : stored())
const listeners = new Set<() => void>()
const show = () => { (window as unknown as { applyLook?: (l: Look) => void }).applyLook?.(now); listeners.forEach((f) => f()) }

export const look = () => now
export function setLook(change: Partial<Look>): void {
  now = readLook(JSON.stringify({ ...now, ...change }))
  try { localStorage.setItem(KEY, JSON.stringify(now)) } catch { /* private window: until the page is closed */ }
  show()
}
export function useLook(): Look {
  return useSyncExternalStore((f) => { listeners.add(f); return () => { listeners.delete(f) } }, look)
}
if (typeof window !== 'undefined') {
  window.addEventListener('storage', (e) => { if (e.key === KEY) { now = readLook(e.newValue); show() } })
  window.matchMedia?.('(prefers-color-scheme: light)').addEventListener('change', show)
}
