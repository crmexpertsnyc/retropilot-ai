export interface Notice {
  reason: 'taken' | 'port' | 'silent' | 'error'
  text: string
  /** This copy can ask the C64 for the picture; whoever has it now loses it. */
  canTake: boolean
  others: { name: string; url: string }[]
}

const LOCAL = ['localhost', '127.0.0.1', '[::1]']

/** Copies this browser can open: 127.0.0.1 is only the right computer when this page came from there too. */
export function reachable(others: Notice['others'], here: string): Notice['others'] {
  return others.filter((o) => {
    try {
      return LOCAL.includes(here) || !LOCAL.includes(new URL(o.url).hostname)
    } catch {
      return false
    }
  })
}
