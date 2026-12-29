import { useSyncExternalStore } from 'react'
import { get, post } from './api'

export interface UpdateStatus {
  version: string; checkedAt: string | null; newer: boolean; latest: string | null; url: string | null; notes: string | null
  source: 'release' | 'git' | null; error: string | null; behind: number | null; repo: string; git: boolean; canApply: boolean; command: string; packaged: boolean
}
/** idle; installing: the new version is on its way; slow: it did not come back in time. */
export type UpdatePhase = 'idle' | 'installing' | 'slow'
interface State { st: UpdateStatus | null; phase: UpdatePhase; later: string | null }

const LOOK_EVERY = 20_000, ASK_EVERY = 3_000, PATIENCE = 6 * 60_000
const LATER = 'c64.update.later'
const putOff = () => { try { return sessionStorage.getItem(LATER) } catch { return null } }
let state: State = { st: null, phase: 'idle', later: putOff() }
const heard = new Set<() => void>()
let timer = 0

const set = (change: Partial<State>) => { state = { ...state, ...change }; heard.forEach((f) => f()) }
/** The banner, the list and the settings show the same state, whoever asked for it. */
export const setUpdate = (st: UpdateStatus) => set({ st })
export const lookForUpdate = () => { if (state.phase !== 'installing') get<UpdateStatus>('/api/system/update').then(setUpdate).catch(() => {}) }

/** Not now: this version is only offered by the small button until the browser is closed. */
export const updateLater = () => {
  const later = state.st?.latest ?? ''
  try { sessionStorage.setItem(LATER, later) } catch { /* private window */ }
  set({ later })
}

function subscribe(f: () => void) {
  heard.add(f)
  if (heard.size === 1) { lookForUpdate(); timer = window.setInterval(lookForUpdate, LOOK_EVERY) }
  return () => { heard.delete(f); if (!heard.size) window.clearInterval(timer) }
}
export const useAppUpdate = () => useSyncExternalStore(subscribe, () => state)

/** Asks the person, installs, waits until another version answers and loads its pages. False: not started. */
export async function installUpdate(): Promise<boolean> {
  const { st, phase } = state
  if (!st || phase === 'installing') return false
  if (!window.confirm(`Install ${st.latest ?? 'the new version'} now? RetroPilot restarts by itself. Your settings, library and saves are kept.`)) return false
  await post('/api/system/update/apply')
  set({ phase: 'installing' })
  const until = Date.now() + PATIENCE
  const ask = async () => {
    // while it restarts nothing answers: that is expected
    const now = await get<UpdateStatus>('/api/system/update').catch(() => null)
    if (now && now.version !== st.version) window.location.reload()
    else if (Date.now() > until) set({ phase: 'slow' })
    else window.setTimeout(ask, ASK_EVERY)
  }
  window.setTimeout(ask, ASK_EVERY)
  return true
}
