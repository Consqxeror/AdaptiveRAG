export type RuntimeMode = 'extractive' | 'ai';
export type Readiness = { database: 'connected'; mode: RuntimeMode; database_engine: 'sqlite' | 'postgresql' };

export function parseReadiness(value: unknown): Readiness {
  if (typeof value !== 'object' || value === null) throw new Error('Invalid health response');
  const data = value as Record<string, unknown>;
  if (data.database !== 'connected' || (data.mode !== 'extractive' && data.mode !== 'ai') || (data.database_engine !== 'sqlite' && data.database_engine !== 'postgresql')) {
    throw new Error('Invalid health response');
  }
  return {database: data.database, mode: data.mode, database_engine: data.database_engine};
}
export async function getReadiness(signal?: AbortSignal): Promise<Readiness> {
  const response = await fetch('/api/v1/health/ready', {signal, credentials: 'same-origin', cache: 'no-store', headers: {Accept: 'application/json'}});
  if (!response.ok) throw new Error(`Backend unavailable (${response.status})`);
  return parseReadiness(await response.json());
}
