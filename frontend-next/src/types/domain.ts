export type Profile = {id: string; name: string; email: string};
export type DocumentSummary = {id: string; name: string; kind: string; status: string; chunks: number};
export type ConversationSummary = {id: string; title: string};
function object(value: unknown): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) throw new Error('Invalid API payload');
  return value as Record<string, unknown>;
}
function str(value: unknown): string { if (typeof value !== 'string') throw new Error('Invalid API string'); return value; }
function array(value: unknown): unknown[] { if (!Array.isArray(value)) throw new Error('Invalid API list'); return value; }
export function parseProfile(value: unknown): Profile {
  const row = object(value); return {id: str(row.id), name: str(row.name), email: str(row.email)};
}
export function parseDocuments(value: unknown): DocumentSummary[] {
  return array(value).map(item => { const row = object(item); const chunks = row.chunks ?? 0;
    if (typeof chunks !== 'number' || !Number.isInteger(chunks) || chunks < 0) throw new Error('Invalid chunk count');
    return {id: str(row.id), name: str(row.name), kind: str(row.kind), status: str(row.status), chunks}; });
}
export function parseConversations(value: unknown): ConversationSummary[] {
  return array(value).map(item => {const row = object(item); return {id: str(row.id), title: row.title === null ? 'Untitled conversation' : str(row.title)};});
}
