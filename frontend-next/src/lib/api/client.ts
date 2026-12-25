export class ApiError extends Error {
  readonly status: number;
  constructor(status: number) { super(`Request failed (${status})`); this.name = 'ApiError'; this.status = status; }
}
/** Same-origin read adapter. Mutations use the workspace service. */
export async function readApi(path: string, signal?: AbortSignal): Promise<unknown> {
  if (!/^\/[a-z0-9/-]+$/.test(path) || path.includes('//')) throw new Error('Invalid API path');
  const response = await fetch(`/api/v1${path}`, {signal, credentials: 'same-origin', cache: 'no-store', headers: {Accept: 'application/json'}});
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}
