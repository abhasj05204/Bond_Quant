export const publicDemo = process.env.NEXT_PUBLIC_DEMO === '1';
export const batchLimit = publicDemo ? 100 : 1000;
export const requestTimeout = publicDemo ? 120000 : 60000;

const base = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/\/$/, '');

export async function post<T>(path: string, payload: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch(base + path, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload), signal,
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error?.message || `API returned HTTP ${response.status}`);
  }
  if (!body) throw new Error('The API returned an empty or invalid response.');
  return body as T;
}

export async function health(signal?: AbortSignal): Promise<boolean> {
  const response = await fetch(base + '/health', { signal, cache: 'no-store' });
  if (!response.ok) return false;
  const body = await response.json().catch(() => null);
  return body?.status === 'ok';
}
