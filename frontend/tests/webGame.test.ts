import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import vm from 'node:vm'
import { GAMES, checkLevel, damage, dressed, embedCode, neutral, moreHeroes, paint, readGame, webPackage, writeGame, type WebLevel } from '../src/services/webGame.ts'
import { zip } from '../src/services/zip.ts'

const page = readFileSync(new URL('../public/games/super-crm-brothers/index.html', import.meta.url), 'utf8')
const game = readGame(page)

test('the shipped game: every level can be finished with jumps of at most 4 blocks wide and 3 high, and nobody gets stuck', () => {
  assert.equal(game.levels.length, 5)
  for (const l of game.levels) { const c = checkLevel(l); assert.deepEqual([l.id, c.problems, c.warnings], [l.id, [], []]); assert.ok(l.parts.length === 10 && c.crowd <= 5) }
})

test('the page needs nothing from outside', () => {
  assert.equal(/https?:\/\/|<link|<img|src=|import\s*\(|fetch\(|eval\(/.test(page), false)
})

test('a gap of 5 and a climb of 4 are found, and a trap too', () => {
  const flat = (rows: Record<number, string>): WebLevel => ({ id: '1', name: 'T', theme: 'fields', music: 'overworld', signs: [], rooms: [], parts: [Array.from({ length: 11 }, (_, y) => rows[y] ?? '.'.repeat(20))] })
  const gap = (n: number) => { const g = ('#'.repeat(6) + '.'.repeat(n)).padEnd(20, '#'); return checkLevel(flat({ 8: '.P................E.', 9: g, 10: g })) }
  assert.deepEqual(gap(4).problems, []); assert.match(gap(5).problems[0], /way ends near column 6/)
  const wall = (n: number) => { const r: Record<number, string> = { 8: '.P................E.', 9: '#'.repeat(20), 10: '#'.repeat(20) }; for (let y = 9 - n; y < 9; y++) r[y] = (r[y] ?? '.'.repeat(20)).replace(/^(.{9})./, '$1B'); return checkLevel(flat(r)) }
  assert.deepEqual(wall(3).problems, []); assert.equal(wall(4).problems.length, 1)
  assert.match(checkLevel(flat({ 4: '.P................E.', 5: '#####....###########', 8: '.....BBBB...........', 9: '.....#..#...........', 10: '.....####...........' })).problems.join(), /^$/)
  assert.match(checkLevel(flat({ 3: '.P................E.', 4: '#####....###########', 5: '....#....#..........', 6: '....#....#..........', 7: '....#....#..........', 8: '....#....#..........', 9: '....######..........' })).problems.join(), /stuck/)
})

test('an own game keeps the levels and loses the names and brands of the first one', () => {
  const mine = neutral(game, 'x1'); assert.deepEqual(mine.heroes.map((h) => h.name), ['ALEX', 'BO', 'CLEO', 'DREW', 'EVE', 'FINN', 'GIA', 'HUGO', 'IVY', 'JAY', 'KIT', 'LEO']); assert.equal(damage({ ...mine, heroes: mine.heroes.slice(0, 2), banners: undefined }), '')
  const text = JSON.stringify(mine)
  assert.equal(damage(mine), ''); assert.deepEqual(mine.levels[2].parts, game.levels[2].parts)
  assert.equal(/crm|elevait|retropilot\.ai|staten|excelius|spreadsheet|"JP"|michal"?,|daria"?,|copilot|outreach|revenue|founder|princess|hubspot|engagepro|linkedin|gwen"?,|nandini"?,|agustin"?,|hesham"?,|fernando"?,|julien"?,|liam"?,|omer"?,/i.test(text.replace(/"sprite":"\w+"/g, '')), false, text.match(/.{20}(crm|elevait|excelius|spreadsheet|founder|princess).{20}/i)?.[0])
})

test('texts can never become a program', () => {
  const evil = neutral(game, 'x2'); evil.title = '</title><script>alert(1)</script>'; evil.story = ['</script><script>alert(1)</script>']
  const out = writeGame(page, evil)
  assert.equal(out.match(/<script/g)?.length, page.match(/<script/g)?.length)
  assert.deepEqual(readGame(out).story, evil.story)
  assert.equal(readGame(writeGame(page, { ...evil, title: "$& $1 $' cash" })).title, "$& $1 $' cash")
  assert.throws(() => readGame('<html></html>'), /no game/)
  assert.throws(() => readGame(JSON.stringify({ ...game, levels: [{ ...game.levels[0], parts: [['x']] }] })), /damaged/)
})

test('what exists once is moved when it is drawn again', () => {
  const l = paint(game.levels[0], 0, 5, 7, 'P'), n = (c: string) => l.parts.flat().join('').split(c).length - 1
  assert.equal(n('P'), 1); assert.equal(l.parts[0][7][5], 'P'); assert.equal(paint(l, 0, 5, 7, '#'), l)
  assert.equal(paint(game.levels[0], 10, 5, 5, 'E'), game.levels[0])
})

const rules = () => vm.runInNewContext(`${/<script id="rules">([\s\S]*?)<\/script>/.exec(page)![1]};({loadLevel,step,retry,newRun,place,startBoss,moving,free,solid,tile,g:()=>G,heard:sounds,clear:()=>{sounds.length=0}})`, { document: { getElementById: () => ({ textContent: JSON.stringify(game) }) } })

test('each level has a secret for each hero, and it opens', () => {
  const R = rules()
  for (const [n, hero] of [0, 1, 2, 3, 4].flatMap((n) => [[n, 0], [n, 2]])) {
    R.loadLevel(R.newRun(hero), n); let g = R.g(), T: number[] = []
    for (let x = 0; x < g.w; x++) for (let y = 0; y < 11; y++) if (R.tile(x, y) === 'T') T = [x, y]
    R.place([T[0] - 13, T[1]]); for (let i = 0; i < 90; i++) R.step(i === 30 ? 32 : 0)
    assert.equal(g.count.secrets, 1, `target ${n}`); assert.ok(R.heard.includes(`card:${game.levels[n].secrets![0][0]}`)); assert.ok(g.gate.every(([x, y]: number[]) => R.tile(x, y) === '.'))
    R.loadLevel(R.newRun(1), n); g = R.g(); R.place(g.doors['3'][0]); R.step(0); R.step(4); assert.equal(g.region, 0)
    for (let i = 0; i < 80; i++) R.step(0)
    R.step(64); R.step(0); R.step(4); assert.equal(g.region, 1, `door ${n}`); R.step(0); for (let i = 0; i < 30; i++) R.step(0); R.step(4); assert.equal(g.region, 0)
  }
})

test('the agents of the third hero bring what lies near, hidden leads too, and nothing from farther away', () => {
  const R = rules(); R.loadLevel(R.newRun(2), 0); const g = R.g(), near: number[][] = [], far: number[][] = []
  for (let x = 0; x < g.w; x++) for (let y = 0; y < 11; y++) if (R.tile(x, y) === 'h') near.push([x, y])
  const [x, y] = near[0]; let foot = y; while (!R.solid(x, foot + 1)) foot++
  for (let i = 0; i < g.w; i++) for (let j = 0; j < 11; j++) if ('oqsh'.includes(R.tile(i, j)) && Math.abs(i - x) > 9) far.push([i, j, R.tile(i, j)])
  R.place([x, foot]); g.p.shield = 9999; R.step(0); R.step(64); for (let i = 0; i < 200; i++) R.step(0)
  assert.equal(R.tile(x, y), '.'); assert.ok(far.length > 5 && far.every(([i, j, c]) => R.tile(i as number, j as number) === c as unknown))
})

test('the rules: never more than eight things move, and a new life begins on firm ground with control', () => {
  const R = rules()
  let seed = 11; const dice = () => (seed = seed * 48271 % 2147483647) / 2147483647
  for (let run = 0; run < 160; run++) {
    R.loadLevel(R.newRun(run % 12), run % 5); const g = R.g(); g.run.lives = 99; let held = 0
    const spots: number[][] = []; for (let x = 3; x < g.w - 3; x++) for (let y = 1; y < 9; y++) if (R.free(x * 16 + 8, (y + 1) * 16, 6, 20) && R.solid(x, y + 1)) spots.push([x, y])
    const at = spots[Math.floor(dice() * spots.length)]; R.place(at); if (g.arena && at[0] >= 220) R.startBoss()
    for (let i = 0; i < 1500; i++) {
      if (i % 7 === 0) { const r = dice(); held = (r < .45 ? 2 : r < .7 ? 1 : 0) | (dice() < .35 ? 16 : 0) | (dice() < .2 ? 32 : 0) | (dice() < .05 ? 64 : 0) | (dice() < .1 ? 8 : 0) | (dice() < .08 ? 4 : 0) }
      R.step(held); R.clear(); const p = g.p
      assert.ok(R.moving() <= 8); assert.ok(g.over || R.free(p.x, p.y, p.hw - 1, p.h - 1), `in a wall ${g.n} ${p.x} ${p.y}`)
      if (g.over === 'exit' || g.over === 'won') break
      if (g.over && g.overT > 60) { R.retry(); for (let k = 0; k < 20; k++) R.step(0); assert.ok(g.p.ground); if (!g.boss) { for (let k = 0; k < 12; k++) R.step(2); assert.ok(g.p.vx > 1.5 || g.p.hurt) } }
    }
  }
})

test('heroes have looks of their own: who is tallest, who is slim, and an older game gets them too', () => {
  const [jp, michal, daria] = game.heroes.map((h) => h.look!)
  assert.ok(game.heroes.every((h) => h.name === 'MICHAL' || h.look!.tall < michal.tall))
  assert.ok(michal.tall > daria.tall && daria.tall >= jp.tall); assert.deepEqual([jp.build, michal.build, daria.build], ['broad', 'slim', 'slim'])
  assert.match(daria.head.join(''), /7+g+/)
  const old = neutral(game, 'x3'); for (const h of old.heroes) delete h.look
  assert.equal(damage(old), ''); assert.deepEqual(dressed(old, game).heroes.map((h) => h.look), game.heroes.map((h) => h.look))
  const bad = neutral(game, 'x4'); bad.heroes[0].look!.head[0] = '<script>........'
  assert.match(damage(bad), /picture of a hero/)
  const noFerry = neutral(game, 'x5'); delete noFerry.harbor; assert.equal(damage(noFerry), '')
})

test('the package for the web is a real zip with the game in it, and the embed code can not break out', async () => {
  const { mkdtempSync, writeFileSync } = await import('node:fs'), { execFileSync } = await import('node:child_process'), { tmpdir } = await import('node:os')
  const file = `${mkdtempSync(`${tmpdir()}/rp`)}/a.zip`
  writeFileSync(file, Buffer.from(await zip(webPackage(page, game.title)).arrayBuffer()))
  const out = execFileSync(process.platform === 'win32' ? 'python' : 'python3', ['-X', 'utf8', '-c', "import sys,zipfile;z=zipfile.ZipFile(sys.argv[1]);assert z.testzip() is None;print(z.namelist());sys.stdout.write(z.read('index.html').decode())", file], { maxBuffer: 1e7 }).toString().replaceAll('\r\n', '\n')
  assert.ok(out.startsWith("['index.html', 'manifest.webmanifest', 'sw.js', 'icon.svg', 'HOW TO PUT IT ON THE WEB.txt']\n"))
  const inside = out.slice(out.indexOf('\n') + 1)
  assert.deepEqual(readGame(inside), game); assert.equal(inside.replace(/<link rel="manifest".*\n/, ''), page)
  const odd = webPackage('<head></head>', '<b>"&: x'); assert.equal(JSON.parse(odd['manifest.webmanifest']).name, '<b>"&'); assert.match(odd['icon.svg'], />B<\/text>/)
  for (const src of [...JSON.parse(odd['manifest.webmanifest']).icons.map((i: { src: string }) => i.src), 'sw.js']) assert.ok(src in odd)
  const code = embedCode('https://a.b/"><script>', '"><script>'); assert.equal(code.includes('<script'), false); assert.match(code, /^<iframe [^<]*><\/iframe>$/)
})

test('twelve heroes: nobody has the weapon, the special and the speed of somebody else, and one can add and remove', () => {
  assert.deepEqual(game.heroes.map((h) => h.name), ['JP', 'MICHAL', 'DARIA', 'GWEN', 'PRINCESS', 'NANDINI', 'AGUSTIN', 'HESHAM', 'FERNANDO', 'JULIEN', 'LIAM', 'OMER'])
  assert.equal(new Set(game.heroes.map((h) => h.weapon + h.special + h.speed)).size, 12); assert.ok(game.heroes.every((h) => h.knows))
  const more = { ...game }; while (more.heroes.length < 24) more.heroes = moreHeroes(more); assert.equal(damage(more), ''); assert.notEqual(damage({ ...game, heroes: moreHeroes(more) }), '')
  assert.equal(game.heroes[1].look!.head.join('').includes('88888'), false); const omer = game.heroes[11].look!; assert.deepEqual([omer.build, omer.sleeve], ['slim', 'e']); assert.ok(game.heroes.every((h) => h.name === 'OMER' || h.look!.sleeve !== 'e'))
  for (const sprite of ['jp', 'captive', 'switch0', 'constructor']) assert.notEqual(damage({ ...game, heroes: [game.heroes[0], { ...game.heroes[1], sprite }] }), '', sprite)
})

test('each level teaches one product and asks about it', () => {
  assert.deepEqual(game.levels.map((l) => l.lesson![0]), ['CRM EXPERTS ONLINE', 'CRMCOPILOT.AI', 'OUTREACHCOPILOT.AI', 'ENGAGEPROCRM.AI', 'REVENUE OS BY ELEVAIT IQ'])
  assert.ok(game.levels.every((l) => l.quiz!.answers.length === 3)); assert.ok(neutral(game, 'x6').levels.every((l) => !l.lesson && !l.quiz && !l.secrets))
  const cards = game.levels.flatMap((l) => [l.lesson!, ...l.secrets!]).map((c) => c[0]); assert.equal(new Set(cards).size, 15)
  assert.match(damage({ ...game, levels: [{ ...game.levels[0], secrets: [['ONE']] }] }), /teaches/)
  const quiz = (q: object) => damage({ ...game, levels: [{ ...game.levels[0], quiz: { ...game.levels[0].quiz!, ...q } }] })
  assert.equal(quiz({}), ''); for (const q of [{ right: 3 }, { answers: ['ONE'] }, { answers: ['A', ' '] }, { ask: ['x'.repeat(49)] }]) assert.match(quiz(q), /teaches/)
})

test('the way to the C64 version shows only inside RetroPilot, and its example is there', () => {
  assert.match(page, /<a id="c64" href="\/play-on-c64\/super-crm-brothers" hidden>/)
  assert.match(page, /home = location\.pathname === '\/games\/super-crm-brothers\/index\.html'/)
  assert.match(page, /c64\.hidden = !\(home && \(S\.name === 'title' \|\| S\.name === 'menu'\)\)/)
  const c64 = GAMES[0].c64
  const example = JSON.parse(readFileSync(new URL(`../../backend/app/gamestudio/engines/platformer/example-${c64.example}.json`, import.meta.url), 'utf8')) as { title: string; heroes: string[] }
  assert.equal(example.title, c64.title.toUpperCase())
  assert.equal(example.heroes.length, readGame(page).heroes.length)
})
