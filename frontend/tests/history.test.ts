import test from 'node:test'
import assert from 'node:assert/strict'
import { clearHistory, restoreHistory, saveHistory } from '../src/lib/history.ts'

const record = {
  id: 'test', text: 'Review', timestamp: new Date().toISOString(),
  sentiment: 'negative', confidence: .8, probabilities: { positive: .2, negative: .8 },
  model_version: 'test-v1', latency_ms: 5,
} as const

test('history survives reload, cancellation and confirmed deletion', () => {
  let raw: string | null = null
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
    getItem: () => raw,
    setItem: (_key: string, value: string) => { raw = value },
    removeItem: () => { raw = null },
  } })
  assert.equal(saveHistory([record]), '')
  assert.equal(clearHistory(() => false), false)
  assert.deepEqual(restoreHistory().entries, [record])
  assert.equal(clearHistory(() => true), true)
  assert.deepEqual(restoreHistory().entries, [])
  raw = JSON.stringify([record, { ...record, timestamp: 'bad' }, { ...record, confidence: 2 }, null])
  assert.deepEqual(restoreHistory().entries, [record])
  raw = '{'
  assert.ok(restoreHistory().warning)
  assert.deepEqual(restoreHistory().entries, [])
})

test('blocked storage produces a warning', () => {
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, get() { throw new Error() } })
  assert.ok(restoreHistory().warning)
  assert.ok(saveHistory([record]))
})
