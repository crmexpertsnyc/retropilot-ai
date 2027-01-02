import { get, post, qs } from './api'
import type { SortOrder } from './api'

export type Show = 'all' | 'versions' | 'maybe' | 'questions' | 'answered' | 'unreadable'
export interface TidyVersion {
  files: string[]; format: string; disks: number; region: string | null; note: string | null; ok: boolean; copies: string[][]
}
export interface TidyGame {
  id: number; title: string; year: number | null; publisher: string | null; state: 'ready' | 'maybe'; why: string; versions: TidyVersion[]
}
export interface TidyQuestion {
  id?: string; kind: string; text: string; titles: string[]; files: string[]
  options?: { answer: string; label: string }[]          // missing in a report of an older version
}
export interface TidyAnswered { id: string; text: string; titles: string[]; label: string }
export interface TidyUnreadable { path: string; why: string }
export interface TidyReport {
  at: string; folders: string[]; region: 'PAL' | 'NTSC' | null; files: number; games: number; ready: number; questions: number; answered: number
  revised: string | null
  counts: { picked: number; copies: number; versions: number; maybe: number; unreadable: number }
  notes: Record<string, number>; pickedBytes: number
}
export interface TidyStatus {
  scan: { running: boolean; phase: 'finding' | 'reading' | 'matching' | null; done: number; total: number; error: string | null }
  report: TidyReport | null
}

/** A game of the report that is not in the library yet. `suggested` is false for another version or extra from the same zip. */
export interface TidyMissing {
  id: number; title: string; format: string; disks: number; size: number; from: string; suggested: boolean; why: string | null
}
export interface TidyPlan {
  at: string | null; scanAgain: boolean
  inLibrary: Record<string, { gameId: number; title: string; how: 'same' | 'title' }>
  missing: TidyMissing[]
}
export interface TidyAddJob {
  running: boolean; done: number; total: number; stopped: boolean
  added: { id: number; title: string; gameId: number }[]; failed: { id: number; title: string; why: string }[]
}

export const tidy = {
  plan: () => get<TidyPlan>('/api/tidy/library'),
  add: (at: string, ids: number[]) => post<TidyAddJob>('/api/tidy/library', { at, ids }),
  addJob: () => get<TidyAddJob>('/api/tidy/library/job'),
  addStop: () => post('/api/tidy/library/cancel'),
  status: () => get<TidyStatus>('/api/tidy'),
  scan: (folders: string[], region: string | null) => post<TidyStatus>('/api/tidy/scan', { folders, region }),
  cancel: () => post('/api/tidy/cancel'),
  answer: (question: string, answer: string | null) => post<TidyStatus>('/api/tidy/answer', { question, answer }),
  rows: <T>(show: Show, q: string, offset: number, sort: SortOrder = 'title') =>
    get<{ total: number; items: T[] }>(`/api/tidy/games${qs({ show, q, offset, limit: 50, sort })}`),
}
