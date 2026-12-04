// Deterministic contracts for the exact Markdown examples, not agent efficacy or DB tests.
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
const root = path.resolve(__dirname, '../../..');

// Read a named fenced example; examples are not duplicated in this test file.
function snippet(relative, name) {
  const text = readFileSync(path.join(root, relative), 'utf8');
  const marker = `<!-- executable-example: ${name} -->`;
  assert.equal(text.split(marker).length, 2, `one marker required: ${name}`);
  const match = text.split(marker)[1].match(/^\s*```javascript\n([\s\S]*?)\n```/);
  assert.ok(match, `missing JavaScript fence: ${name}`);
  return match[1];
}
const driver = 'skills/driver/driver-validate-api-inputs.md';
// No process, require, fetch or credentials are provided to the example context.
const helpers = vm.runInNewContext(
  snippet(driver, 'api-inputs') + '\n' + snippet(driver, 'api-errors') +
  '\n({ InputError, positiveInteger, utcTimestamp, identifier, seedFromRequest, apiErrorHandler })',
  Object.create(null), { timeout: 1000 }
);
const { InputError, positiveInteger, utcTimestamp, identifier, seedFromRequest, apiErrorHandler } = helpers;
// Return a valid request with one caller-controlled field overridden by a test.
function valid(overrides = {}) {
  return { customerId: 'customer-A', timestamp: '2026-01-01T12:00:00Z', ...overrides };
}

test('positive integers are full safe values; defaults apply only to omission', () => {
  const options = { defaultValue: 100, max: 10000 };
  for (const [raw, expected] of [[undefined, 100], [1, 1], ['7', 7], [10000, 10000]]) {
    assert.equal(positiveInteger(raw, options), expected);
  }
  for (const raw of [0, -1, 1.5, '1.5', '1junk', '7e2', '01', '', ' 1', [7], {}, null,
    true, NaN, Infinity, Number.MAX_SAFE_INTEGER + 1, 10001]) {
    assert.throws(() => positiveInteger(raw, options), InputError);
  }
  assert.throws(() => positiveInteger(undefined, { max: 100 }), InputError);
});

test('UTC timestamps validate type, full format and real calendar date', () => {
  for (const value of ['2026-01-01T12:00:00Z', '2024-02-29T12:00:00.123Z']) {
    assert.equal(utcTimestamp(value).toISOString(), value.length === 20 ? value.slice(0, -1) + '.000Z' : value);
  }
  for (const raw of [undefined, null, 0, true, ['2026-01-01'], {}, '01/02/2026',
    '2026-01-01', '2026-02-30T12:00:00Z', '2025-02-29T12:00:00Z',
    '2026-01-01T24:00:00Z', '2026-01-01T12:00:00+00:00', '2026-01-01T12:00:00.1Z']) {
    assert.throws(() => utcTimestamp(raw), InputError);
  }
});

test('identifiers reject operator objects, arrays and out-of-contract values', () => {
  assert.equal(identifier('customer-A_1'), 'customer-A_1');
  for (const raw of [undefined, null, 1, false, {}, { $ne: null }, ['customer-A'], '', ' ', 'x'.repeat(65)]) {
    assert.throws(() => identifier(raw), InputError);
  }
});

test('all invalid request fields reject before the write callback is invoked', async () => {
  let writes = 0;
  const write = async () => { writes++; };
  for (const body of [null, [], valid({ count: 0 }), valid({ count: -1 }), valid({ count: '1junk' }),
    valid({ count: [7] }), valid({ timestamp: null }), valid({ timestamp: ['2026-01-01'] }),
    valid({ customerId: { $eq: 'customer-A' } })]) {
    await assert.rejects(seedFromRequest(body, write), InputError);
  }
  assert.equal(writes, 0);
});

test('valid requests invoke the write callback once with converted values', async () => {
  let writes = 0;
  const result = await seedFromRequest(valid(), async ({ count, customerId, timestamp }) => {
    writes++;
    assert.equal(count, 100);
    assert.equal(customerId, 'customer-A');
    assert.equal(timestamp.toISOString(), '2026-01-01T12:00:00.000Z');
    return 'written';
  });
  assert.equal(writes, 1);
  assert.equal(result, 'written');
});

test('known JSON/input errors stay 4xx; unexpected errors stay generic', () => {
  for (const [error, expected] of [[new InputError('private input'), 400],
    [{ type: 'entity.parse.failed', status: 400, message: 'raw body' }, 400],
    [{ type: 'entity.too.large', status: 413 }, 413], [new Error('private connection value'), 500]]) {
    let status, body;
    const response = { status(value) { status = value; return this; }, json(value) { body = value; return this; } };
    apiErrorHandler(error, {}, response, () => assert.fail('unexpected next'));
    assert.equal(status, expected);
    assert.ok(body.error);
    assert.ok(!JSON.stringify(body).includes('private') && !JSON.stringify(body).includes('raw body'));
  }
});
