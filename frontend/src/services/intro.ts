/** The introduction shows by itself once per device, on the first visit to Home. */
const KEY = 'c64.intro.seen'
/** The version this device was last told about; "new" on a device that has only just begun. */
const VERSION_KEY = 'c64.version'

/** Whether to say "RetroPilot was updated": this device knew another version, or was here before versions were kept. */
export const wasUpdated = (known: string | null, version: string, beenHere: boolean): boolean =>
  known === null ? beenHere : known !== 'new' && known !== version

export function updateNews(version: string): boolean {
  try {
    if (wasUpdated(localStorage.getItem(VERSION_KEY), version, !!localStorage.getItem('c64.tour.done'))) return true
    localStorage.setItem(VERSION_KEY, version)
  } catch { /* private window */ }
  return false
}
export const updateRead = (version: string): void => { try { localStorage.setItem(VERSION_KEY, version) } catch { /* private window */ } }
export const introSeen = (): void => {
  try {
    if (introDue()) localStorage.setItem(VERSION_KEY, 'new')
    localStorage.setItem(KEY, '1')
  } catch { /* private window */ }
}
/** Someone who has been here before (tour done or closed) isn't stopped by it. */
export function introDue(): boolean {
  try { return !localStorage.getItem(KEY) && !localStorage.getItem('c64.tour.done') } catch { return false }
}
