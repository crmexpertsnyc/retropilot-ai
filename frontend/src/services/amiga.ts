/** What a person chose for one Amiga game on this device. */
export interface AmigaSetup {
  machine: 'a500' | 'a500plus' | 'a1200'
  video: 'pal' | 'ntsc'
  rom: 'aros' | 'own'
  port: 1 | 2
  fast: boolean
}
export const AMIGA_DEFAULT: AmigaSetup = { machine: 'a500plus', video: 'pal', rom: 'aros', port: 2, fast: true }
export const MACHINE_NAMES: Record<AmigaSetup['machine'], string> = {
  a500: 'Amiga 500 (1 MB)', a500plus: 'Amiga 500 Plus (4 MB)', a1200: 'Amiga 1200 (6 MB)',
}

const key = (id: number) => `amiga.game.${id}`

export function readSetup(text: string | null): AmigaSetup {
  let s: Partial<AmigaSetup> = {}
  try { s = JSON.parse(text || '{}') ?? {} } catch { /* unreadable: start with the usual choice */ }
  return {
    machine: s.machine && Object.hasOwn(MACHINE_NAMES, s.machine) ? s.machine : AMIGA_DEFAULT.machine,
    video: s.video === 'ntsc' ? 'ntsc' : 'pal', rom: s.rom === 'own' ? 'own' : 'aros',
    port: s.port === 1 ? 1 : 2, fast: s.fast !== false,
  }
}
export const loadSetup = (id: number) => { try { return readSetup(localStorage.getItem(key(id))) } catch { return AMIGA_DEFAULT } }
export const keepSetup = (id: number, s: AmigaSetup) => { try { localStorage.setItem(key(id), JSON.stringify(s)) } catch { /* private window */ } }

export interface AmigaDisk { name: string; label: string; url: string }

/** The disks of a game in their order; a save disk comes last and is only offered in the menu. */
export function amigaDisks(files: { name: string; format: string; disk: number; url: string; label?: string | null; role?: string | null }[]): AmigaDisk[] {
  const adf = files.filter((f) => f.format === 'adf')
  const play = adf.filter((f) => f.role !== 'save'), save = adf.filter((f) => f.role === 'save')
  return [...play.map((f) => ({ name: f.name, url: f.url, label: play.length > 1 ? (/^disk/i.test(f.label ?? '') ? f.label! : `Disk ${f.disk}${f.label ? ` (${f.label})` : ''}`) : 'The disk' })),
    ...save.map((f) => ({ name: f.name, url: f.url, label: 'Save disk' }))]
}

/** Address of the player page. Only the first disk goes in when the second is a save disk. */
export function playerUrl(s: AmigaSetup, disks: AmigaDisk[], volume: number): string {
  const q = new URLSearchParams({ machine: s.machine, video: s.video, rom: s.rom, port: String(s.port), fast: s.fast ? '1' : '0', volume: String(volume), disks: JSON.stringify(disks) })
  if (disks[1]?.label === 'Save disk') q.set('one', '1')
  return `/emulator/amiga.html?${q}`
}

/** Saved with the state. A state holds no system ROM, so it only continues with the same kind of ROM. */
export const saveCore = (rom: AmigaSetup['rom']) => `vAmiga 6.0.1 ${rom === 'own' ? 'own Kickstart' : 'AROS'}`
export const romOfSave = (core?: string): AmigaSetup['rom'] => (core?.includes('Kickstart') ? 'own' : 'aros')

/** Plain words about a file chosen as Kickstart, or null when it can be used. */
export function romProblem(data: Uint8Array): string | null {
  if (String.fromCharCode(...data.subarray(0, 11)) === 'AMIROMTYPE1') return 'This Kickstart file is encrypted (Amiga Forever). Export it there as a plain ROM file first.'
  if (![262144, 524288].includes(data.length)) return 'This is not a Kickstart file. One is exactly 256 KB or 512 KB.'
  return null
}

// ---- a person's own Kickstart: only in this browser, read by public/emulator/amiga.html. It is never sent to the app.
export interface OwnRom { name: string; data: Uint8Array }
function store<T>(mode: IDBTransactionMode, work: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  return new Promise((ok, no) => {
    const open = indexedDB.open('retropilot-amiga', 1)
    open.onupgradeneeded = () => open.result.createObjectStore('rom')
    open.onerror = () => no(open.error)
    open.onsuccess = () => {
      const tx = open.result.transaction('rom', mode)
      const r = work(tx.objectStore('rom'))
      tx.oncomplete = () => { open.result.close(); ok(r.result) }
      tx.onerror = () => { open.result.close(); no(tx.error) }
    }
  })
}
export const ownRom = () => store<OwnRom | undefined>('readonly', (s) => s.get('kick'))
export const keepRom = (rom: OwnRom) => store('readwrite', (s) => s.put(rom, 'kick'))
export const dropRom = () => store('readwrite', (s) => s.delete('kick'))

async function through(data: Uint8Array, how: 'pack' | 'unpack'): Promise<Uint8Array> {
  const zip = how === 'pack' ? new CompressionStream('gzip') : new DecompressionStream('gzip')
  return new Uint8Array(await new Response(new Blob([data as BlobPart]).stream().pipeThrough(zip)).arrayBuffer())
}
/** States are about 10 MB, mostly empty memory: packed they are far smaller. */
export const pack = (d: Uint8Array) => through(d, 'pack')
export const unpack = (d: Uint8Array) => (d[0] === 0x1f && d[1] === 0x8b ? through(d, 'unpack') : Promise.resolve(d))
