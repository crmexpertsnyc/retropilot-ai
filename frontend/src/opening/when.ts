/** When an opening plays. Kept apart from the drawing, so it can be tested. */
export type When = 'visit' | 'day' | 'always'
/** Pages that must show at once: the TV, a guest's phone, a stream, a game that is being continued. */
const NEVER = ['/stream-view', '/desktop', '/tv', '/netplay', '/emulate/', '/bbs/']

export function shouldOpen(o: { opening: string; when: When; path: string; seenThisVisit: boolean; lastDay: string | null; today: string }): boolean {
  if (o.opening === 'off' || NEVER.some((p) => o.path.startsWith(p))) return false
  return o.when === 'always' || (o.when === 'visit' ? !o.seenThisVisit : o.lastDay !== o.today)
}
/** Another one than the last time. */
export function another(ids: string[], last: string | null, chance: number): string {
  const rest = ids.length > 1 ? ids.filter((x) => x !== last) : ids
  return rest[Math.min(rest.length - 1, Math.floor(chance * rest.length))]
}
