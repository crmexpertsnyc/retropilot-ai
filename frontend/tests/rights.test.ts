import assert from 'node:assert/strict'
import test from 'node:test'
import { filterAmiga, isPlatform, isRights, wayToGet } from '../src/services/rights.ts'

const item = (tag: string, url: string, gameId: number | null = null) => ({ gameId, url, rights: { tag } }) as never

test('only proven freeware is added by the app itself', () => {
  assert.equal(wayToGet(item('freeware', 'https://gamescoffer.co.uk/x')), 'add')
  assert.equal(wayToGet(item('link', 'https://dev.itch.io/x')), 'itch')
  assert.equal(wayToGet(item('link', 'https://gamescoffer.co.uk/x')), 'open')
  assert.equal(wayToGet(item('link', 'https://evil.example/a.itch.io/')), 'open')
  assert.equal(wayToGet(item('buy', 'https://dev.itch.io/x')), 'buy')
  assert.equal(wayToGet(item('link', 'https://dev.itch.io/x', 4)), 'play')
})

test('filters combine, and unknown values in the address are ignored', () => {
  const list = [{ title: 'Aquanaut', maker: 'Phil', source: 'coffer', rights: { tag: 'freeware' } }, { title: 'Moon', maker: 'Dev', source: 'itch', rights: { tag: 'link' } }] as never
  assert.equal(filterAmiga(list, { q: 'phil aqua', source: '', rights: '' }).length, 1)
  assert.equal(filterAmiga(list, { q: '', source: 'itch', rights: 'freeware' }).length, 0)
  assert.ok(isRights('buy') && !isRights('toString') && !isRights(null) && isPlatform('amiga') && !isPlatform('constructor'))
})
