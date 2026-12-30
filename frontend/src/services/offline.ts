import { useSyncExternalStore } from 'react'

/** Is offline mode on? Told by the server with every health check (Layout asks every half minute). */
let on = false
const listeners = new Set<() => void>()
export const offlineNow = () => on
export function setOffline(value: boolean) {
  if (value === on) return
  on = value
  listeners.forEach((f) => f())
}
const subscribe = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f) } }
export const useOffline = () => useSyncExternalStore(subscribe, offlineNow)

export interface NetworkPlace { what: string; who: string; when: string; where: 'internet' | 'home' | 'both'; note?: string; state: 'on' | 'stopped' | 'home only' }
