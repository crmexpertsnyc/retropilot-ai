import assert from 'node:assert/strict'
import { test } from 'node:test'
import { AMIGA_DEFAULT, amigaDisks, playerUrl, readSetup, romOfSave, romProblem, saveCore } from '../src/services/amiga.ts'

const f = (disk: number, more = {}) => ({ name: `g${disk}.adf`, format: 'adf', disk, url: `/api/media/${disk}/file/g${disk}.adf`, ...more })

test('Amiga: reads what was chosen and ignores nonsense', () => {
  assert.deepEqual(readSetup(null), AMIGA_DEFAULT)
  assert.deepEqual(readSetup('{broken'), AMIGA_DEFAULT)
  assert.deepEqual(readSetup('null'), AMIGA_DEFAULT)
  assert.deepEqual(readSetup('{"machine":"toString","video":"ntsc","port":1,"fast":false}'), { machine: 'a500plus', video: 'ntsc', rom: 'aros', port: 1, fast: false })
})
test('Amiga: lists the disks in order with a save disk last', () => {
  assert.deepEqual(amigaDisks([f(99, { role: 'save' }), f(1), f(2, { label: 'Data' }), f(3, { label: 'Disk 3 of 3' })]).map((d) => d.label), ['Disk 1', 'Disk 2 (Data)', 'Disk 3 of 3', 'Save disk'])
  assert.deepEqual(amigaDisks([f(1), { ...f(2), format: 'd64' }]).map((d) => d.label), ['The disk'])
})
test('Amiga: keeps a save disk out of the second drive', () => {
  const url = (files: ReturnType<typeof f>[]) => new URL(playerUrl(AMIGA_DEFAULT, amigaDisks(files), 0.5), 'http://x').searchParams
  assert.deepEqual(url([f(1), f(2)]).has('one'), false)
  assert.deepEqual(url([f(1), f(9, { role: 'save' })]).get('one'), '1')
})
test('Amiga: knows which system a save needs', () => {
  assert.deepEqual(romOfSave(saveCore('own')), 'own')
  assert.deepEqual(romOfSave(saveCore('aros')), 'aros')
  assert.deepEqual(romOfSave(undefined), 'aros')
})
test('Amiga: says why a file is no Kickstart', () => {
  assert.equal(romProblem(new Uint8Array(524288)), null)
  assert.equal(romProblem(new Uint8Array(262144)), null)
  assert.ok(romProblem(new Uint8Array(1000))?.includes('256 KB'))
  assert.ok(romProblem(new TextEncoder().encode('AMIROMTYPE1xxxx'))?.includes('encrypted'))
})
