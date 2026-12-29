/** When What's new was last looked at on this device. */
const SEEN_KEY = 'c64.newsSeenAt'
export function newsSeenAt(): string {
  try { return localStorage.getItem(SEEN_KEY) || new Date(Date.now() - 3 * 86400000).toISOString() } catch { return new Date().toISOString() }
}
export function markSeen() {
  try { localStorage.setItem(SEEN_KEY, new Date().toISOString()) } catch { /* private mode */ }
}
