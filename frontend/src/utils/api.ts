import type { GenerateParams, GenerateResponse } from '../types';

const API_BASE = import.meta.env.DEV ? '/api' : '';

export async function generateNames(params: GenerateParams): Promise<GenerateResponse> {
  const res = await fetch(`${API_BASE}/names/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status}`);
  }
  return res.json();
}

export async function listDatabases(): Promise<{ code: string; display: string; repo: string }[]> {
  const res = await fetch(`${API_BASE}/names/databases`);
  if (!res.ok) {
    throw new Error(`API error: ${res.status}`);
  }
  const data = await res.json();
  return data.databases;
}
