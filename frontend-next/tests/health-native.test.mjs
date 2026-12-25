// Lightweight tests for the dependency-free API adapter, using Node's type stripping.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseReadiness, getReadiness } from '../src/lib/health.ts';
test('parses a valid backend payload', () => {
  assert.deepEqual(parseReadiness({database:'connected', mode:'extractive', database_engine:'sqlite'}), {database:'connected', mode:'extractive', database_engine:'sqlite'});
  assert.equal(parseReadiness({database:'connected', mode:'ai', database_engine:'postgresql'}).mode, 'ai');
});
test('rejects malformed and unknown values', () => {
  for (const value of [null, undefined, {}, {database:'connected', mode:'ai', database_engine:'other'}]) {
    assert.throws(() => parseReadiness(value), /Invalid health response/);
  }
});
test('requests live readiness endpoint and propagates response', async (t) => {
  t.mock.method(globalThis, 'fetch', async (path, options) => {
    assert.equal(path, '/api/v1/health/ready');
    assert.equal(options.cache, 'no-store');
    return Response.json({database:'connected', mode:'extractive', database_engine:'sqlite'});
  });
  assert.equal((await getReadiness()).database_engine, 'sqlite');
});
test('reports HTTP failures rather than fake availability', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => new Response(null, {status:503}));
  await assert.rejects(getReadiness(), /Backend unavailable \(503\)/);
});
