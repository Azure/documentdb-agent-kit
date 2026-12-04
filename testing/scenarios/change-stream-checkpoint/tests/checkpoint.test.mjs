import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { isDeepStrictEqual } from 'node:util';
import { deserialize, serialize } from 'node:v8';

// Run the published Correct example, not a second implementation of its loop.
const rule = readFileSync(new URL('../../../../skills/driver/driver-change-stream-checkpoint.md', import.meta.url), 'utf8');
const code = rule.match(/^## Correct\n[\s\S]*?^```javascript\n([\s\S]+?)^```$/m)[1];
const { consumePayments } = await import(`data:text/javascript,${encodeURIComponent(code + '\nexport { consumePayments };')}`);

// Synthetic opaque tokens (not a service format). A plain JSON round-trip loses Buffer fidelity.
const token = id => ({ position: Buffer.from(id), part: { lane: 2 } });
const copy = value => deserialize(serialize(value));
const key = { _id: 'payment-events:receipts:v1' };
function fixture() {
  // Only these stores and the source journal survive a simulated consumer restart.
  const state = { checkpoint: null, journal: [], receipts: new Map() };
  function run({ arrivals = [], fault = '', closeFails = false, startFresh = false } = {}) {
    const opened = [], effects = [], saved = [];
    let closes = 0;
    const checkpoints = {
      async findOne(query) {
        assert.deepEqual(query, key);
        if (fault === 'read') throw new Error(fault);
        return copy(state.checkpoint);
      },
      async updateOne(query, update, options) {
        assert.deepEqual(query, key);
        assert.deepEqual(options, { upsert: true });
        const value = update.$set.token;
        const id = state.journal.find(event => isDeepStrictEqual(event._id, value))?.documentKey._id;
        assert.ok(id, 'checkpoint must be the full event token');
        assert.ok(state.receipts.has(id), 'checkpoint attempted before durable effect');
        if (fault === `before-checkpoint:${id}`) throw new Error(fault);
        if (fault === `unack-checkpoint:${id}`) return { acknowledged: false };
        state.checkpoint = { ...query, token: copy(value) };
        saved.push(id);
        if (fault === `after-checkpoint:${id}`) throw new Error(fault);
        return { acknowledged: true };
      },
    };
    const receipts = {
      async updateOne({ _id: id }, update, options) {
        await Promise.resolve(); // receiving an event is not a committed effect
        effects.push(id);
        if (fault === `handler:${id}`) throw new Error(fault);
        if (fault === `unacknowledged:${id}`) return { acknowledged: false };
        assert.deepEqual(options, { upsert: true });
        assert.deepEqual(update, { $setOnInsert: { orderId: `order-${id}` } });
        if (!state.receipts.has(id)) state.receipts.set(id, copy(update.$setOnInsert));
        return { acknowledged: true };
      },
    };
    const events = {
      watch(pipeline, options) {
        opened.push(copy(options));
        assert.deepEqual(pipeline, [{ $match: { operationType: 'insert' } }]);
        const index = 'resumeAfter' in options
          ? state.journal.findIndex(event => isDeepStrictEqual(event._id, options.resumeAfter))
          : state.journal.length - 1;
        const invalid = 'resumeAfter' in options && index === -1;
        // These inserts arrive after opening; an initial watch does not backfill.
        for (const id of arrivals) state.journal.push({
          _id: token(id), documentKey: { _id: id }, fullDocument: { orderId: `order-${id}` },
        });
        return {
          async *[Symbol.asyncIterator]() {
            if (invalid) throw new Error('unusable token');
            yield* copy(state.journal.slice(index + 1));
          },
          async close() { closes++; if (closeFails) throw new Error('close failed'); },
        };
      },
    };
    const done = consumePayments(events, receipts, checkpoints, { startFresh });
    return { done, opened, effects, saved, get closes() { return closes; } };
  }
  return { state, run };
}

for (const [fault, receiptExists, lastSaved] of [
  ['handler:B', false, 'A'],             // work failed before committing
  ['before-checkpoint:B', true, 'A'],    // work committed; checkpoint did not
  ['after-checkpoint:B', true, 'B'],     // checkpoint committed; acknowledgement lost
]) {
  test(`reopen after ${fault}`, async () => {
    const { state, run } = fixture();
    const first = run({ startFresh: true, arrivals: ['A', 'B', 'C'], fault });
    await assert.rejects(first.done, new RegExp(fault));
    assert.deepEqual(first.opened, [{}]);
    assert.equal(first.closes, 1);
    assert.deepEqual(first.effects, ['A', 'B']);
    assert.equal(state.receipts.has('B'), receiptExists);
    const priorReceipt = state.receipts.get('B');
    assert.deepEqual(state.checkpoint.token, token(lastSaved));

    const reopened = run();
    await reopened.done;
    assert.deepEqual(reopened.opened, [{ resumeAfter: token(lastSaved) }]);
    assert.deepEqual(reopened.effects, lastSaved === 'A' ? ['B', 'C'] : ['C']);
    assert.deepEqual(reopened.saved, reopened.effects);
    assert.deepEqual([...state.receipts.keys()], ['A', 'B', 'C']);
    if (receiptExists) assert.strictEqual(state.receipts.get('B'), priorReceipt);
    assert.deepEqual(state.checkpoint.token, token('C'));
    assert.equal(reopened.closes, 1);
  });
}

test('lost, unreadable and malformed checkpoints never select a fresh start', async () => {
  const { state, run } = fixture();
  for (const [checkpoint, args, error] of [
    [null, {}, /Missing checkpoint/],
    [null, { startFresh: true, fault: 'read' }, /read/],
    [{ ...key }, { startFresh: true }, /Missing token/],
  ]) {
    state.checkpoint = checkpoint;
    const result = run(args);
    await assert.rejects(result.done, error);
    assert.deepEqual(result.opened, []);
  }
  state.checkpoint = { ...key, token: token('unknown') };
  const rejected = run({ startFresh: true });
  await assert.rejects(rejected.done, /unusable token/);
  assert.deepEqual(rejected.opened, [{ resumeAfter: token('unknown') }]);
  assert.deepEqual(rejected.saved, []);
  assert.equal(rejected.closes, 1);
});

test('an unacknowledged first effect cannot establish a checkpoint, even if close fails', async () => {
  const { state, run } = fixture();
  const stopped = run({ startFresh: true, arrivals: ['A'], fault: 'unacknowledged:A', closeFails: true });
  await assert.rejects(stopped.done, error => {
    assert.ok(error instanceof AggregateError);
    assert.deepEqual(error.errors.map(e => e.message), ['Receipt write not acknowledged', 'close failed']);
    return true;
  });
  assert.equal(state.checkpoint, null);
  assert.deepEqual(stopped.saved, []);
  assert.equal(stopped.closes, 1);
  await assert.rejects(run().done, /Missing checkpoint/);
});

test('an unacknowledged checkpoint stops consumption before the next receipt', async () => {
  const { state, run } = fixture();
  const stopped = run({ startFresh: true, arrivals: ['A', 'B', 'C'], fault: 'unack-checkpoint:B' });
  await assert.rejects(stopped.done, /Checkpoint write not acknowledged/);
  assert.deepEqual(stopped.effects, ['A', 'B']);
  assert.deepEqual(state.checkpoint.token, token('A'));
  assert.equal(stopped.closes, 1);
});
