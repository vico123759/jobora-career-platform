import { useEffect, useState } from 'react';
import { ApiError, apiFetch, apiStream } from '../lib/api';
import { MarkdownRenderer } from '../components/MarkdownRenderer';

interface Report { id: number; query: string; status: string; summary?: string; created_at: string; }

export function DeepResearchPage() {
  const [query, setQuery] = useState('');
  const [reports, setReports] = useState<Report[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [canRetry, setCanRetry] = useState(false);

  const load = () => apiFetch<Report[]>('/research').then(setReports).catch(() => {});
  useEffect(() => { load(); }, []);

  const run = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMsg(null);
    try {
      let streamedSummary = '';
      await apiStream('/research', { query, stream: true }, (text) => {
        streamedSummary += text;
        setMsg(streamedSummary);
      });
      setQuery('');
      setMsg(null);
      await load();
    } catch (err: any) {
      setMsg(err.message);
      setCanRetry(err instanceof ApiError && err.retryable);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold">Deep Research</h1>
      <p className="text-sm text-zinc-400 mt-1">Structured company, role, and salary research reports.</p>
      <form onSubmit={run} className="mt-5 flex gap-2">
        <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="e.g. Research junior backend engineer interview process at Paystack" className="flex-1 px-4 py-2.5 rounded-lg bg-[#191922] border border-zinc-700 text-sm" required minLength={5} />
        <button type="submit" disabled={loading} className="px-5 py-2.5 rounded-lg bg-purple-600 text-sm font-medium">{loading ? 'Researching...' : 'Run Research'}</button>
      </form>
      {msg && <div className="mt-4 p-3 rounded-lg bg-red-950/60 border border-red-800 text-sm text-red-200 flex items-center justify-between gap-3"><span>{msg}</span>{canRetry && <button type="button" onClick={(e) => run(e as unknown as React.FormEvent)} disabled={loading} className="px-2 py-1 border border-red-700 rounded">Retry</button>}</div>}
      <div className="mt-6 space-y-4">
        {reports.map((r) => (
          <div key={r.id} className="p-5 rounded-xl bg-[#191922] border border-zinc-800">
            <div className="font-semibold text-purple-300">{r.query}</div>
            <div className="mt-2"><MarkdownRenderer content={r.summary || ''} /></div>
          </div>
        ))}
      </div>
    </div>
  );
}
