/** Levels of a lane game: the same limits as in backend/app/gamestudio/engines/service_lanes/design.py. */
export const GUESTS = ['easy', 'hurried', 'demanding', 'vip', 'prospect', 'loyal', 'ghost', 'creeper', 'dodger'] as const
export type Guest = (typeof GUESTS)[number]
export const HAZARDS = ['stop', 'slow', 'hurry', 'crowd', 'lure', 'creep', 'hold', 'return'] as const
/** So many can be chosen for one level. */
export const MOST_HAZARDS = 4
export type Hazard = (typeof HAZARDS)[number]
export const SCENES: [string, string][] = [['auto', 'One that fits the name'], ['garage', 'Garage'], ['shop', 'Shop'], ['kitchen', 'Kitchen'], ['agency', 'Office'], ['tower', 'City'], ['cloud', 'Cloud and servers'], ['factory', 'Factory'], ['brain', 'Robots and chips'], ['storm', 'Storm']]
/** `gap` is in pictures, 50 in a second. `who` is drawn by lot: a kind that stands there twice comes twice as often. */
export interface LaneLevel { name: string; lanes: number; speed: number; customers: number; gap: number; who: Guest[]; hazards: Hazard[]; boss: boolean; scene: string; bonus: 'none' | 'catch' | 'hit' | 'find' | 'order'; bonus_name: string }

export const MAX_LANE_LEVELS = 12
const PLACES = 8

export const laneSeconds = (level: LaneLevel) => level.customers * level.gap / 50

/** How many of eight people are of each kind. The engine fills its eight places by going round the list, so this does it too. */
function places(level: LaneLevel): Guest[] {
  return Array.from({ length: PLACES }, (_, i) => level.who[i % level.who.length])
}
export const share = (level: LaneLevel, kind: Guest) => places(level).filter((k) => k === kind).length

/** Another share for one kind. The others give or take, the largest first, so there are always eight. */
export function mix(level: LaneLevel, kind: Guest, wanted: number): Guest[] {
  const n = Object.fromEntries(GUESTS.map((k) => [k, share(level, k)])) as Record<Guest, number>
  n[kind] = Math.max(0, Math.min(PLACES, Math.round(wanted)))
  const others = GUESTS.filter((k) => k !== kind)
  const sum = () => GUESTS.reduce((s, k) => s + n[k], 0)
  while (sum() > PLACES) n[others.reduce((a, b) => n[b] > n[a] ? b : a)]--
  while (sum() < PLACES) n[others.reduce((a, b) => n[b] > n[a] ? b : a)]++
  return GUESTS.flatMap((k) => Array<Guest>(n[k]).fill(k))
}
