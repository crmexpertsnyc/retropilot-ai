import { useSyncExternalStore } from 'react'
import { get, post } from './api'

export interface UpdateStatus {
  version: string; checkedAt: string | null; newer: boolean; latest: string | null; url: string | null; notes: string | null
  source: 'release' | 'git' | null; error: string | null; behind: number | null; repo: string; git: boolean; canApply: boolean; command: string; packaged: boolean
  /** This browser may install it: RetroPilot's own computer, or signed in with the password. */
  mayApply?: boolean
  /** The last "Update now", from its log. */
  run?: { state: 'running' | 'finished' | 'failed'; text: string; at: string } | null
}
/** idle; installing: the new version is on its way; slow: it did not come back in time; failed: the log says why. */
export type UpdatePhase = 'idle' | 'installing' | 'slow' | 'failed'
interface State { st: UpdateStatus | null; phase: UpdatePhase; later: string | null; asking: boolean; step: string }

const LOOK_EVERY = 20_000, ASK_EVERY = 3_000, PATIENCE = 10 * 60_000
const LATER = 'c64.update.later'
const putOff = () => { try { return sessionStorage.getItem(LATER) } catch { return null } }
let state: State = { st: null, phase: 'idle', later: putOff(), asking: false, step: '' }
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

/** The question is part of the page: a browser can swallow its own dialogs without a word. */
export const askUpdate = (asking = true) => set({ asking })

/** What the person sees when the update stopped: the reason, and the one command that always works. */
export const REPAIR = 'irm https://raw.githubusercontent.com/crmexpertsnyc/retropilot-ai/main/scripts/install.ps1 | iex'

/** After the person said yes: installs, waits until another version answers and loads its pages. False: not started. */
export async function installUpdate(): Promise<boolean> {
  const { st, phase } = state
  if (!st || phase === 'installing') return false
  await post('/api/system/update/apply')
  set({ phase: 'installing', step: '' })
  const until = Date.now() + PATIENCE
  const ask = async () => {
    // while it restarts nothing answers: that is expected
    const now = await get<UpdateStatus>('/api/system/update').catch(() => null)
    if (now && now.version !== st.version) window.location.reload()
    else if (now?.run?.state === 'failed') set({ st: now, phase: 'failed', step: now.run.text })
    else if (now?.run?.state === 'running' && now.run.text !== state.step) { set({ step: now.run.text }); window.setTimeout(ask, ASK_EVERY) }
    else if (Date.now() > until) set({ phase: 'slow' })
    else window.setTimeout(ask, ASK_EVERY)
  }
  window.setTimeout(ask, ASK_EVERY)
  return true
}
