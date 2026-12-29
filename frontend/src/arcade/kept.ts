import { readDaily } from './medals'
import type { Daily } from './medals'

/** Best scores and the game of the day, kept in this browser. */
const KEY = 'c64.arcade'
export interface Kept { best: Record<string, number>; quiet: boolean; daily: Daily }
export function kept(): Kept {
  let k: Partial<Kept> = {}
  try { k = JSON.parse(localStorage.getItem(KEY) || '{}') ?? {} } catch { /* broken: start over */ }
  return { best: k.best && typeof k.best === 'object' ? k.best : {}, quiet: !!k.quiet, daily: readDaily(k.daily) }
}
export const keep = (k: Kept) => { try { localStorage.setItem(KEY, JSON.stringify(k)) } catch { /* private window */ } }
