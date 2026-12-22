import type { QueryResponse, TableMetadata, HistoryItem, HealthInfo } from './types';

const rawBase = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '');
const BASE_URL = rawBase
  ? (rawBase.endsWith('/api') ? rawBase : `${rawBase}/api`)
  : '/api';

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export async function postQuery(question: string): Promise<QueryResponse> {
  const res = await fetch(`${BASE_URL}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  });
  return handleResponse<QueryResponse>(res);
}

export async function getSchema(): Promise<TableMetadata[]> {
  const res = await fetch(`${BASE_URL}/schema`);
  return handleResponse<TableMetadata[]>(res);
}

export async function getHistory(): Promise<HistoryItem[]> {
  const res = await fetch(`${BASE_URL}/history`);
  return handleResponse<HistoryItem[]>(res);
}

export async function deleteHistoryItem(id: number): Promise<void> {
  const res = await fetch(`${BASE_URL}/history/${id}`, { method: 'DELETE' });
  await handleResponse<unknown>(res);
}

export async function clearHistory(): Promise<void> {
  const res = await fetch(`${BASE_URL}/history`, { method: 'DELETE' });
  await handleResponse<unknown>(res);
}

export async function getHealth(): Promise<HealthInfo> {
  const res = await fetch(`${BASE_URL}/health`);
  return handleResponse<HealthInfo>(res);
}
