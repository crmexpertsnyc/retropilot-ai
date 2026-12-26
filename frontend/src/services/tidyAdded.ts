import type { TidyAddJob } from './tidy'

/** What to say when adding is over. */
export function addedText(j: TidyAddJob): string {
  const games = (n: number) => `${n.toLocaleString()} ${n === 1 ? 'game' : 'games'}`
  const parts = [j.added.length === 1 ? `${j.added[0].title} is in your library.` : `${games(j.added.length)} added to your library.`]
  if (!j.added.length) parts[0] = 'Nothing was added.'
  if (j.failed.length) parts.push(`${games(j.failed.length)} could not be added.`)
  if (j.stopped) parts.push('You stopped it before the end.')
  return parts.join(' ')
}
