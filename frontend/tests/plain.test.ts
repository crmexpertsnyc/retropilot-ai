import assert from 'node:assert/strict'
import test from 'node:test'
import { plain } from '../src/services/plain.ts'

test('a label loses the picture in front and nothing else', () => {
  assert.equal(plain('💾 Storage & drives'), 'Storage & drives')
  assert.equal(plain('🕹️ 2 joysticks'), '2 joysticks')
  assert.equal(plain('1541 drive'), '1541 drive')
})
