/** Medals for the arcade and the game of the day. Pure, so the rules can be tested. */
export type Medal = 'bronze' | 'silver' | 'gold'
export const LEVELS: Medal[] = ['bronze', 'silver', 'gold']
/** Points for bronze, silver and gold. */
export const GOALS: Record<string, [number, number, number]> = {
  cable: [100, 250, 500], pier: [200, 600, 1200], comets: [200, 600, 1200], stack: [10, 20, 35], avenue: [285, 760, 1520], echo: [5, 10, 15],
  skyline: [5, 15, 30], typein: [200, 600, 1200], landing: [150, 400, 800], rally: [30, 80, 150], grid: [60, 200, 400], pairs: [120, 300, 600],
}
export function medalOf(id: string, score: number): Medal | null {
  const got = (GOALS[id] ?? []).filter((n) => score >= n).length
  return got ? LEVELS[got - 1] : null
}
/** The next medal and the points it takes; null when gold is there. */
export function nextMedal(id: string, score: number): { medal: Medal; at: number } | null {
  const i = (GOALS[id] ?? []).findIndex((n) => score < n)
  return i < 0 ? null : { medal: LEVELS[i], at: GOALS[id][i] }
}

/** The day where the player is, as a number. */
export const dayOf = (now = new Date()) => Math.floor((now.getTime() - now.getTimezoneOffset() * 60000) / 86400000)
export const seeded = (n: number) => { let x = (Math.abs(Math.floor(n)) % 2147483646) + 1; return () => { x = (x * 16807) % 2147483647; return x / 2147483647 } }
// Without Type-In: it needs a keyboard, and today's game is for phones too.
const DAILY = ['cable', 'comets', 'landing', 'stack', 'pairs', 'skyline', 'rally', 'pier', 'grid', 'avenue', 'echo']
/** The same game, the same course and the same goal for everybody on one day. Bronze from Monday to Friday, silver at the weekend. */
export function dailyOf(day: number): { id: string; goal: number; seed: number } {
  const weekend = [2, 3].includes(day % 7) // day 0 was a Thursday
  const id = DAILY[day % DAILY.length]
  return { id, goal: GOALS[id][weekend ? 1 : 0], seed: day * 7919 + 13 }
}

export interface Daily { day: number; best: number; /** the last day the goal was reached */ won: number; streak: number; most: number }
export const NO_DAILY: Daily = { day: 0, best: 0, won: 0, streak: 0, most: 0 }
export function readDaily(raw: unknown): Daily {
  const r = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>
  return Object.fromEntries(Object.keys(NO_DAILY).map((k) => [k, typeof r[k] === 'number' && Number.isFinite(r[k]) && (r[k] as number) >= 0 ? Math.floor(r[k] as number) : 0])) as unknown as Daily
}
export function played(d: Daily, day: number, score: number): Daily {
  const best = d.day === day ? Math.max(d.best, score) : score, next = { ...d, day, best }
  if (score < dailyOf(day).goal || d.won === day) return next
  const streak = d.won === day - 1 ? d.streak + 1 : 1
  return { ...next, won: day, streak, most: Math.max(d.most, streak) }
}
/** Days in a row that still count: today or yesterday was reached. */
export const streakOf = (d: Daily, day: number) => (d.won === day || d.won === day - 1 ? d.streak : 0)
