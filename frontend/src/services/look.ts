import { useSyncExternalStore } from 'react'

/**
 * How RetroPilot looks on this device: Settings, Look. Kept in this browser, so a phone can be dark while the PC is
 * light. index.html puts it on the page before the first picture is drawn (window.applyLook).
 */
export interface Look {
  /** The whole interface: as it is now, or as it was up to 0.21 (services/surface.ts). */
  ui: 'new' | 'legacy'
  theme: 'dark' | 'light' | 'auto'
  color: 'blue' | 'green' | 'amber' | 'red' | 'purple' | 'cyan' | 'pink'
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
  /** The pet in the menu. */
  pet: 'off' | 'cat' | 'dog' | 'robot'
  /** A tick for each button. */
  clicks: 'off' | 'on'
  /** Minutes without anybody before the screen saver comes. */
  saver: 'off' | '5' | '10' | '30'
  saverKind: 'random' | 'stars' | 'bounce' | 'tracks' | 'landscape' | 'clock'
  /** The film while RetroPilot loads. */
  opening: 'random' | 'boot' | 'demo' | 'harbor' | 'tape' | 'disk' | 'tv' | 'flight' | 'level' | 'off'
  openingWhen: 'visit' | 'day' | 'always'
  openingLength: 'short' | 'normal' | 'long'
  openingSound: boolean
  /** Your own line in it. */
  greeting: string
}

export const PLAIN_LOOK: Look = {
  ui: 'new', theme: 'dark', color: 'blue', size: 'normal', font: 'retro', reading: 'easy', motion: 'auto', start: '/', pins: ['/library', '/stream', '/game-studio'], hide: [],
  scenery: 'moving', lines: 'off', pet: 'cat', clicks: 'off', saver: 'off', saverKind: 'random', opening: 'random', openingWhen: 'visit', openingLength: 'normal', openingSound: false, greeting: '',
}
export const HOME_PARTS: [string, string][] = [
  ['keys', 'Row of buttons'], ['fun', 'Picture buttons, game and question of the day'], ['moment', "Today's C64 moment"], ['week', 'This week in C64'], ['events', 'Coming up'],
  ['foryou', 'For you'], ['yourweek', 'Your week'], ['achievements', 'Achievements'], ['hardware', 'New hardware'], ['machine', 'Machine and drives'],
]
export const MAX_PINS = 8

const KEY = 'c64.look'
export const CHOICES = {
  ui: ['new', 'legacy'],
  theme: ['dark', 'light', 'auto'], color: ['blue', 'green', 'amber', 'red', 'purple', 'cyan', 'pink'], size: ['small', 'normal', 'large', 'huge'],
  font: ['retro', 'c64', 'arcade', 'terminal', 'handheld', 'typewriter', 'plain'], reading: ['easy', 'same'], motion: ['auto', 'less'],
  scenery: ['moving', 'still', 'off'], lines: ['off', 'on'],
  pet: ['off', 'cat', 'dog', 'robot'], clicks: ['off', 'on'], saver: ['off', '5', '10', '30'], saverKind: ['random', 'stars', 'bounce', 'tracks', 'landscape', 'clock'],
  opening: ['random', 'boot', 'demo', 'harbor', 'tape', 'disk', 'tv', 'flight', 'level', 'off'], openingWhen: ['visit', 'day', 'always'], openingLength: ['short', 'normal', 'long'],
}
export const COLORS: [Look['color'], string][] = [
  ['blue', 'C64 blue'], ['green', 'Green'], ['amber', 'Amber'], ['red', 'Red'], ['purple', 'Purple'], ['cyan', 'Cyan'], ['pink', 'Pink'],
]
/** A whole look with one click. Each one sets the same things, so changing from one to another leaves nothing behind. */
export type Worn = Pick<Look, 'theme' | 'color' | 'font' | 'reading' | 'scenery' | 'lines'>
export const THEMES: { id: string; name: string; text: string; set: Worn }[] = [
  { id: 'breadbin', name: 'Breadbin', text: 'How it comes: dark, C64 blue', set: { theme: 'dark', color: 'blue', font: 'retro', reading: 'easy', scenery: 'moving', lines: 'off' } },
  { id: 'night', name: 'Night monitor', text: 'Green on black, with monitor lines', set: { theme: 'dark', color: 'green', font: 'terminal', reading: 'same', scenery: 'moving', lines: 'on' } },
  { id: 'office', name: 'Amber office', text: 'The monitor from work', set: { theme: 'dark', color: 'amber', font: 'c64', reading: 'easy', scenery: 'moving', lines: 'on' } },
  { id: 'hall', name: 'Arcade hall', text: 'Pink light and arcade letters', set: { theme: 'dark', color: 'pink', font: 'arcade', reading: 'easy', scenery: 'moving', lines: 'on' } },
  { id: 'sea', name: 'Deep sea', text: 'Cyan and quiet', set: { theme: 'dark', color: 'cyan', font: 'retro', reading: 'easy', scenery: 'moving', lines: 'off' } },
  { id: 'pocket', name: 'Pocket', text: 'Light and green, for the train', set: { theme: 'light', color: 'green', font: 'handheld', reading: 'easy', scenery: 'moving', lines: 'off' } },
  { id: 'paper', name: 'Paper', text: 'Light, with a typewriter', set: { theme: 'light', color: 'red', font: 'typewriter', reading: 'same', scenery: 'still', lines: 'off' } },
  { id: 'calm', name: 'Calm', text: 'Plain letters, nothing moves at the top', set: { theme: 'dark', color: 'purple', font: 'plain', reading: 'easy', scenery: 'off', lines: 'off' } },
]
export const wears = (l: Look, set: Worn) => (Object.keys(set) as (keyof Worn)[]).every((k) => l[k] === set[k])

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
export function onLook(f: () => void) { listeners.add(f) }
export function setLook(change: Partial<Look>): void {
  now = readLook(JSON.stringify({ ...now, ...change }))
  try { localStorage.setItem(KEY, JSON.stringify(now)) } catch { /* private window: until the page is closed */ }
  show()
}
/** Is the old version on? */
export const useLegacy = () => useLook().ui === 'legacy'
export function useLook(): Look {
  return useSyncExternalStore((f) => { listeners.add(f); return () => { listeners.delete(f) } }, look)
}
if (typeof window !== 'undefined') {
  window.addEventListener('storage', (e) => { if (e.key === KEY) { now = readLook(e.newValue); show() } })
  window.matchMedia?.('(prefers-color-scheme: light)').addEventListener('change', show)
}
