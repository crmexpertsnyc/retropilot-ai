import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import { wasUpdated } from '../src/services/intro.ts'
import { CHOICES, COLORS, MAX_PINS, PLAIN_LOOK, THEMES, readLook, wears } from '../src/services/look.ts'
import { readRecent, withPage } from '../src/services/recent.ts'
import { SECTIONS, sectionOf } from '../src/services/settingsSections.ts'

test('a stored look comes back; anything unknown is put back to how it comes', () => {
  assert.deepEqual(readLook(null), PLAIN_LOOK)
  assert.deepEqual(readLook('{broken'), PLAIN_LOOK)
  assert.deepEqual(readLook('[1]'), PLAIN_LOOK)
  const mine = { ...PLAIN_LOOK, theme: 'light', color: 'amber', size: 'huge', start: '/library', pins: [], hide: ['events'] }
  assert.deepEqual(readLook(JSON.stringify(mine)), mine)
  assert.equal(readLook('{"theme":"pink"}').theme, 'dark')
  for (const start of ['https://example.com', '//example.com', '/\\example.com', 7]) assert.equal(readLook(JSON.stringify({ start })).start, '/')
  assert.deepEqual(readLook('{"pins":["/a","/a",3]}').pins, ['/a'])
  assert.equal(readLook(JSON.stringify({ pins: Array.from({ length: 20 }, (_, i) => `/${i}`) })).pins.length, MAX_PINS)
})

test('a theme sets the same parts as every other, and its values exist', () => {
  assert.equal(new Set(THEMES.map((t) => t.id)).size, THEMES.length)
  for (const t of THEMES) {
    assert.deepEqual(Object.keys(t.set).sort(), Object.keys(THEMES[0].set).sort(), t.id)
    for (const [k, v] of Object.entries(t.set)) assert.ok((CHOICES as Record<string, string[]>)[k].includes(v), `${t.id} ${k}`)
    assert.ok(wears(readLook(JSON.stringify({ ...PLAIN_LOOK, ...t.set })), t.set), t.id)
  }
  assert.ok(wears(PLAIN_LOOK, THEMES[0].set))
  assert.deepEqual(COLORS.map(([id]) => id), CHOICES.color)
  assert.deepEqual([PLAIN_LOOK.saver, PLAIN_LOOK.clicks], ['off', 'off'])
  const css2 = readFileSync(new URL('../src/styles.css', import.meta.url), 'utf8')
  for (const id of CHOICES.color) assert.ok(css2.includes(`.look-${id} {`), id)
})

test('the font: retro unless chosen, a plain look from before is kept, every font is there with its licence', () => {
  assert.equal(readLook('{}').font, 'retro')
  assert.equal(readLook('{"font":"wingdings"}').font, 'retro')
  assert.equal(readLook('{"titles":"plain"}').font, 'plain')
  assert.equal(readLook('{"titles":"plain","font":"arcade"}').font, 'arcade')
  const fonts = readFileSync(new URL('../src/fonts.css', import.meta.url), 'utf8')
  for (const id of CHOICES.font) assert.ok(fonts.includes(`\n[data-font=${id}] { --pixel: `), id)
  for (const [, file] of fonts.matchAll(/url\('\/fonts\/([^']+)'\)/g)) assert.ok(existsSync(new URL(`../public/fonts/${file}`, import.meta.url)), file)
  for (const f of ['jersey-10', 'press-start-2p', 'vt323', 'silkscreen', 'courier-prime']) assert.match(readFileSync(new URL(`../public/fonts/${f}-LICENSE.txt`, import.meta.url), 'utf8'), /SIL Open Font License/i)
})

test('the pages opened last: newest first, each once, six at most, never Home; broken storage is empty', () => {
  assert.deepEqual(withPage(['/a', '/b'], '/b'), ['/b', '/a'])
  assert.deepEqual(withPage(['/a'], '/'), ['/a'])
  assert.equal(['/1', '/2', '/3', '/4', '/5', '/6', '/7', '/8'].reduce(withPage, [] as string[]).length, 6)
  assert.deepEqual(readRecent('{no'), [])
  assert.deepEqual(readRecent('{"a":1}'), [])
  assert.deepEqual(readRecent('["/a",4,"/a"]'), ['/a'])
})

test('every settings address in the app opens the part that holds it', () => {
  assert.equal(sectionOf(''), 'look')
  assert.equal(sectionOf('#nothing'), 'look')
  for (const [hash, id] of [['streaming', 'online'], ['publish', 'online'], ['password', 'access'], ['mcp', 'ai'], ['updates-app', 'updates'], ['library', 'library'], ['memory', 'memory']]) assert.equal(sectionOf(`#${hash}`), id)
  const page = readFileSync(new URL('../src/pages/SettingsPage.tsx', import.meta.url), 'utf8')
  for (const s of SECTIONS) assert.ok(page.includes(`section === '${s.id}'`), s.id)
})

const css = readFileSync(new URL('../src/styles.css', import.meta.url), 'utf8')
const light = (c: string) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const contrast = (a: string, b: string) => {
  const [hi, lo] = [light(a), light(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}
const vars = (selector: string): Record<string, string> => {
  const at = css.indexOf(`\n${selector} {`)
  assert.ok(at >= 0, selector)
  return Object.fromEntries([...css.slice(at, css.indexOf('}', at)).matchAll(/--([\w-]+):\s*(#[0-9a-f]{6})/g)].map((m) => [m[1], m[2]]))
}

test('text can be read in light and dark, in every colour (4.5 to 1)', () => {
  const parts = ':is(.tv, .np, .emu-page, .c64-desktop)'
  const dark = vars(`:root, ${parts}`)
  for (const theme of ['dark', 'light']) for (const color of CHOICES.color) {
    const v = { ...dark, ...(theme === 'light' ? vars(':root[data-theme=light]') : {}),
      ...(color === 'blue' ? {} : vars(`[data-color=${color}], [data-color=${color}] ${parts}`)),
      ...(theme === 'light' && color !== 'blue' ? vars(`[data-color=${color}][data-theme=light]`) : {}) }
    const check = (ink: string, on: string) => assert.ok(contrast(ink, on) >= 4.5, `${theme} ${color}: ${ink} on ${on} is ${contrast(ink, on).toFixed(2)}`)
    for (const ink of ['text', 'muted', 'ok', 'warn', 'bad', 'info', 'accent', 'violet']) for (const on of ['bg', 'bg-2', 'card', 'card-2', 'field']) check(v[ink], v[on])
    check(v['button-ink'], v.button)
    check(v['button-ink'], v['button-over'])
    check('#ffffff', v['accent-2'])
    check(v['screen-ink'], v.screen)
  }
})

test('"RetroPilot was updated" shows after an update, never on a new device', () => {
  assert.equal(wasUpdated('0.23.0', '0.23.1', true), true)
  assert.equal(wasUpdated(null, '0.23.1', true), true) // here before versions were kept
  assert.equal(wasUpdated('0.23.1', '0.23.1', true), false)
  assert.equal(wasUpdated('new', '0.23.1', true), false)
  assert.equal(wasUpdated(null, '0.23.1', false), false)
})

test('the old version: chosen in the look, and it has every colour and size that the pages ask for', () => {
  assert.equal(PLAIN_LOOK.ui, 'new')
  assert.equal(readLook('{"ui":"legacy"}').ui, 'legacy')
  assert.equal(readLook('{"ui":"older"}').ui, 'new')
  const here = (f: string) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8')
  // The script in index.html, on a page of its own: the old version is dark and blue whatever was chosen for the new one.
  const code = here('index.html').match(/<script>([\s\S]*?)<\/script>/)![1]
  const worn = (l: object) => {
    const dataset: Record<string, string> = {}, w: Record<string, (x: object) => void> = {}
    new Function('window', 'document', 'localStorage', 'matchMedia', code)(w, { documentElement: { dataset }, querySelector: () => null }, { getItem: () => null }, () => ({ matches: true }))
    w.applyLook(l)
    return dataset
  }
  const mine = { theme: 'light', color: 'pink', font: 'arcade', lines: 'on', size: 'large' }
  assert.deepEqual([worn(mine).ui, worn(mine).theme, worn(mine).color], ['new', 'light', 'pink'])
  const old = worn({ ...mine, ui: 'legacy' })
  assert.deepEqual([old.ui, old.theme, old.color, old.lines, old.size], ['legacy', 'dark', 'blue', 'off', 'large'])
  // eightbit.css and fonts.css are off the page then: what they define has to be in classic.css.
  const names = (css: string) => new Set([...css.matchAll(/(--[\w-]+)\s*:/g)].map((m) => m[1]))
  const classic = names(here('src/classic.css'))
  for (const n of names(here('src/eightbit.css') + here('src/fonts.css') + here('src/styles.css').split('/* Light:')[0])) assert.ok(classic.has(n), n)
})
