/** The introduction shows by itself once per device, on the first visit to Home. */
const KEY = 'c64.intro.seen'
export const introSeen = (): void => { try { localStorage.setItem(KEY, '1') } catch { /* private window */ } }
/** Someone who has been here before (tour done or closed) isn't stopped by it. */
export function introDue(): boolean {
  try { return !localStorage.getItem(KEY) && !localStorage.getItem('c64.tour.done') } catch { return false }
}
