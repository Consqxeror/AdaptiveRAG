import { describe, expect, it } from 'vitest';
import { parseReadiness } from './health';
describe('readiness contract', () => {
  it('accepts the real SQLite API shape', () => expect(parseReadiness({database:'connected',mode:'extractive',database_engine:'sqlite'}).mode).toBe('extractive'));
  it('rejects malformed or invented statuses', () => { for (const value of [null, {}, {database:'connected',mode:'ai',database_engine:'unknown'}]) expect(() => parseReadiness(value)).toThrow('Invalid health response'); });
});
