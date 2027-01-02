export function normalizeApiBase(raw: string): string {
  const trimmed = (raw || '').trim().replace(/\/+$/, '');
  if (!trimmed) return '';
  return trimmed.endsWith('/api/v1') ? trimmed : `${trimmed}/api/v1`;
}

export const API_BASE = normalizeApiBase(import.meta.env.VITE_API_BASE_URL || '');
if (!API_BASE) {
  throw new Error('VITE_API_BASE_URL must be set. Example: https://jobora-api.onrender.com/api/v1');
}

function errorMessage(status: number, data: any): string {
  if (typeof data?.detail === 'string') return data.detail;
  if (Array.isArray(data?.detail)) {
    const msgs = data.detail
      .map((item: any) => (typeof item?.msg === 'string' ? item.msg.replace(/^Value error,\s*/i, '') : null))
      .filter(Boolean);
    if (msgs.length) return msgs.join(' · ');
  }
  if (data?.detail && typeof data.detail === 'object') {
    const detail = data.detail;
    return `${detail.provider || 'Service'} ${detail.status || status}: ${detail.message || 'Request failed'}`;
  }
  if (data?.message) return data.message;
  return `Request failed (${status})`;
}

export class ApiError extends Error {
  status: number;
  code?: string;
  retryable: boolean;

  constructor(message: string, status: number, code?: string, retryable = false) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.retryable = retryable;
  }
}

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('jobora_token');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 60000);
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers, signal: options.signal || controller.signal });
  } catch (error) {
    if (controller.signal.aborted) throw new Error('Request timed out. Please try again.');
    throw new Error(error instanceof Error ? `Network request failed: ${error.message}` : 'Network request failed.');
  } finally {
    window.clearTimeout(timeout);
  }

  if (!res.ok) {
    let data: any = null;
    try {
      data = await res.json();
    } catch {
      throw new ApiError(
        `Server returned a malformed or non-JSON response (${res.status}). Please try again.`,
        res.status,
        'MALFORMED_RESPONSE',
        res.status === 429 || res.status >= 500,
      );
    }
    const detail = data?.detail && typeof data.detail === 'object' ? data.detail : data;
    throw new ApiError(errorMessage(res.status, data), res.status, detail?.code, Boolean(detail?.retryable));
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export async function apiStream(path: string, body: unknown, onText: (text: string) => void, signal?: AbortSignal): Promise<void> {
  const token = localStorage.getItem('jobora_token');
  const headers: Record<string, string> = { 'Content-Type': 'application/json', Accept: 'text/event-stream' };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const controller = new AbortController();
  const abortFromCaller = () => controller.abort();
  signal?.addEventListener('abort', abortFromCaller, { once: true });
  if (signal?.aborted) controller.abort();
  const timeout = window.setTimeout(() => controller.abort(), 90000);
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { method: 'POST', headers, body: JSON.stringify(body), signal: controller.signal });
  } catch (error) {
    window.clearTimeout(timeout);
    signal?.removeEventListener('abort', abortFromCaller);
    if (controller.signal.aborted) {
      if (signal?.aborted) throw new Error('AI response cancelled.');
      throw new Error('AI response timed out. Please try again.');
    }
    throw new Error(error instanceof Error ? `Network request failed: ${error.message}` : 'Network request failed.');
  }

  if (!res.ok) {
    window.clearTimeout(timeout);
    signal?.removeEventListener('abort', abortFromCaller);
    let data: any = null;
    try { data = await res.json(); } catch { /* ignore */ }
    const detail = data?.detail && typeof data.detail === 'object' ? data.detail : data;
    throw new ApiError(errorMessage(res.status, data), res.status, detail?.code, Boolean(detail?.retryable));
  }
  if (!res.body) {
    window.clearTimeout(timeout);
    signal?.removeEventListener('abort', abortFromCaller);
    throw new Error('The AI service returned an empty stream.');
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split('\n\n');
      buffer = events.pop() || '';
      for (const event of events) {
        const lines = event.split('\n');
        const dataLines = lines.filter((line) => line.startsWith('data:')).map((line) => line.slice(5).trim());
        if (!dataLines.length) continue;
        const data = JSON.parse(dataLines.join('\n'));
        if (lines.some((line) => line === 'event: error')) {
          throw new ApiError(data.message || 'Gemini streaming request failed.', data.status || 502, data.code, Boolean(data.retryable));
        }
        if (data.text) onText(data.text);
      }
    }
  } finally {
    reader.releaseLock();
    signal?.removeEventListener('abort', abortFromCaller);
    window.clearTimeout(timeout);
  }
}
