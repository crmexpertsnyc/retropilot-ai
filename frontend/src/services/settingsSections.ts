/** The parts of Settings, in the order of its menu. `also`: older addresses (/settings#streaming) of cards inside a part. */
export const SECTIONS: { id: string; label: string; hint: string; also?: string[] }[] = [
  { id: 'look', label: 'Look', hint: 'font, light or dark, opening film, colour, text size, Home, menu' },
  { id: 'c64', label: 'My C64', hint: 'address, password, smart plug, joystick bridge', also: ['joybridge'] },
  { id: 'access', label: 'Phones and password', hint: 'open RetroPilot on other devices, install it as an app', also: ['password'] },
  { id: 'library', label: 'Games', hint: 'folders and scanning' },
  { id: 'saves', label: 'Saves and backups', hint: 'saved games, copies of your data' },
  { id: 'ai', label: 'AI', hint: 'key, model, spending, privacy', also: ['mcp'] },
  { id: 'updates', label: 'Updates', hint: 'new versions, how often news is checked', also: ['updates-app'] },
  { id: 'internet', label: 'Internet', hint: 'offline mode, everything that uses the internet', also: ['offline'] },
  { id: 'online', label: 'Publishing and shops', hint: 'itch.io, Vercel, streaming, eBay', also: ['publish', 'streaming'] },
  { id: 'memory', label: 'Memory', hint: 'RAM in use, free up memory' },
  { id: 'advanced', label: 'Advanced', hint: 'logs, servers, what the C64 can do' },
]
export function sectionOf(hash: string): string {
  const id = hash.replace(/^#/, '')
  return SECTIONS.find((s) => s.id === id || s.also?.includes(id))?.id ?? 'look'
}
