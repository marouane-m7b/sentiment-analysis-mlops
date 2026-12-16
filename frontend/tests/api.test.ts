import test from 'node:test'
import assert from 'node:assert/strict'
import { ApiError, isPrediction, models, predict } from '../src/lib/api.ts'
import { demoHistory, percent } from '../src/lib/data.ts'

const valid = {
  sentiment: 'positive', confidence: .95,
  probabilities: { positive: .95, negative: .05 },
  model_version: 'baseline-v1', latency_ms: 12.5,
}
test('validates prediction response shape and ranges', () => {
  assert.equal(isPrediction(valid), true)
  assert.equal(isPrediction({ ...valid, confidence: 2 }), false)
  assert.equal(isPrediction({ ...valid, sentiment: 'neutral' }), false)
  assert.equal(isPrediction({ ...valid, probabilities: null }), false)
  assert.equal(isPrediction({ ...valid, latency_ms: -1 }), false)
})
test('rejects empty input before making a request', async () => {
  await assert.rejects(predict('   ', 'baseline'), (e: unknown) => e instanceof ApiError && e.status === 400)
})
test('sends the contract and validates the response', async () => {
  const original = globalThis.fetch
  globalThis.fetch = async (_url, options) => {
    assert.deepEqual(JSON.parse(String(options?.body)), { text: 'Great!', model: 'baseline' })
    return new Response(JSON.stringify(valid), { status: 200 })
  }
  try { assert.deepEqual(await predict(' Great! ', 'baseline'), valid) }
  finally { globalThis.fetch = original }
})
test('reports validation, server, network and malformed responses', async () => {
  const original = globalThis.fetch
  try {
    for (const status of [422, 500]) {
      globalThis.fetch = async () => new Response('{}', { status })
      await assert.rejects(predict('Hello', 'baseline'), (e: unknown) => e instanceof ApiError && e.status === status)
    }
    globalThis.fetch = async () => { throw new Error('offline') }
    await assert.rejects(predict('Hello', 'baseline'), /Cannot reach/)
    globalThis.fetch = async () => new Response('{}', { status: 200 })
    await assert.rejects(predict('Hello', 'baseline'), /unexpected prediction/)
  } finally { globalThis.fetch = original }
})
test('demo records are deterministic and percentages formatted', () => {
  assert.equal(demoHistory(1700000000000).length, 5)
  assert.deepEqual(demoHistory(1700000000000), demoHistory(1700000000000))
  assert.equal(percent(.95), '95.0%')
})

async function readModels(body: unknown) {
  const original = globalThis.fetch
  globalThis.fetch = async () => Response.json(body)
  try { return await models() }
  finally { globalThis.fetch = original }
}

for (const entry of [
  { name: 'baseline', version: 'baseline-v1', available: true },
  { name: 'baseline', version: null, available: false },
  { name: 'baseline', version: null, available: true },
]) {
  test('preserves baseline metadata ' + JSON.stringify(entry), async () => {
    assert.deepEqual(await readModels({ models: [entry] }), [entry])
  })
}

test('rejects unexpected model responses and accepts an empty inventory', async () => {
  assert.deepEqual(await readModels({ models: [] }), [])
  for (const body of [[], {}, { models: [null] },
    { models: [{ name: 'baseline', version: null, available: 'false' }] },
    { models: [{ name: 'baseline', available: true }] }]) {
    await assert.rejects(readModels(body), /unexpected model list/)
  }
})
