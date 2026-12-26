/** Where a game can run (backend/app/services/play_targets.py answers). */
export interface PlayTargetInfo { id: string; name: string; runs: boolean; ready: 'yes' | 'setup' | 'no'; message: string }
export interface PlayTargets { targets: PlayTargetInfo[]; best: string | null }

/** What to say under the play buttons: why a place can't be used now. Nothing while the C64 is ready. */
export function playNotes(p: PlayTargets | null): string[] {
  if (!p) return []
  const c64 = p.targets.find((t) => t.id === 'c64u')
  const browser = p.targets.find((t) => t.id.startsWith('browser'))
  const notes: string[] = []
  if (c64 && c64.ready === 'no' && c64.message) {
    const instead = browser && browser.ready !== 'no' && !c64.message.includes('Play in browser')
    notes.push(`📺 ${c64.message}${instead ? ' Play in browser works without it.' : ''}`)
  }
  if (browser && browser.ready === 'no' && browser.message && !c64?.runs) notes.push(`💻 ${browser.message}`)
  return notes
}
