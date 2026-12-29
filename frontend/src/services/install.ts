import { useSyncExternalStore } from 'react'

/** RetroPilot in a window of its own, with an icon on the desktop. The browser says when it can do that. */
interface Offer extends Event { prompt(): Promise<unknown>; userChoice: Promise<{ outcome: string }> }
let offer: Offer | null = null
const listeners = new Set<() => void>()
const tell = () => listeners.forEach((f) => f())
if (typeof window !== 'undefined') {
  window.addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); offer = e as Offer; tell() })
  window.addEventListener('appinstalled', () => { offer = null; tell() })
}
export const isApp = () => window.matchMedia('(display-mode: standalone)').matches
export function useInstall(): (() => Promise<void>) | null {
  const now = useSyncExternalStore((f) => { listeners.add(f); return () => { listeners.delete(f) } }, () => offer)
  if (!now) return null
  return async () => { offer = null; await now.prompt(); await now.userChoice; tell() }
}
