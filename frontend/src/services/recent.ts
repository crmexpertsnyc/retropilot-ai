/** The pages opened last on this device, newest first. */
const KEY = 'c64.recent'
const MOST = 6
export function readRecent(text: string | null): string[] {
  try { const got = JSON.parse(text || '[]'); return Array.isArray(got) ? [...new Set(got.filter((x): x is string => typeof x === 'string'))].slice(0, MOST) : [] } catch { return [] }
}
/** Home is always one press away, so it is not kept. */
export function withPage(list: string[], path: string): string[] {
  return path === '/' ? list : [path, ...list.filter((p) => p !== path)].slice(0, MOST)
}
export const recent = (): string[] => { try { return readRecent(localStorage.getItem(KEY)) } catch { return [] } }
export function remember(path: string): void { try { localStorage.setItem(KEY, JSON.stringify(withPage(recent(), path))) } catch { /* private window */ } }
