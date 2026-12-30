import eightbit from '../eightbit.css?inline'
import fonts from '../fonts.css?inline'
import { look, onLook } from './look'

/** What lies on top of styles.css: the 8-bit surface with its fonts, or the stylesheet of the old version. */
const sheet = document.createElement('style')
const modern = eightbit + fonts
let old: string | null = null
let shown = ''

async function wear() {
  const want = look().ui
  if (want === shown) return
  if (want === 'legacy') old ??= (await import('../classic.css?inline')).default
  if (want !== look().ui) return // changed again while it was loading
  shown = want
  sheet.textContent = want === 'legacy' ? old : modern
}

/** Before the first picture. Without the old stylesheet (no connection) the new surface stays. */
export async function startSurface() {
  sheet.textContent = modern
  document.head.append(sheet)
  onLook(() => { void wear().catch(() => {}) })
  await wear().catch(() => {})
}
