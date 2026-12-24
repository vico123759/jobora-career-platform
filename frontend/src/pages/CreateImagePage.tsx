import { useEffect, useState } from 'react';
import { ApiError, apiFetch } from '../lib/api';

interface ImgItem { id: number; prompt: string; image_url: string | null; }

export function CreateImagePage() {
  const [prompt, setPrompt] = useState('');
  const [items, setItems] = useState<ImgItem[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [canRetry, setCanRetry] = useState(false);

  useEffect(() => { apiFetch<ImgItem[]>('/images').then(setItems).catch(() => {}); }, []);

  const generate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMsg(null);
    try {
      const res = await apiFetch<ImgItem>('/images/generate', { method: 'POST', body: JSON.stringify({ prompt }) });
      setItems((prev) => [res, ...prev]);
      setPrompt('');
    } catch (err: any) {
      setMsg(err.message);
      setCanRetry(err instanceof ApiError && err.retryable);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold">Create Image</h1>
      <p className="text-sm text-zinc-400 mt-1">Generate career visuals and Jobi illustrations via your backend Gemini API key.</p>
      <form onSubmit={generate} className="mt-5 flex gap-2">
        <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Describe the image you want to generate..." className="flex-1 px-4 py-2.5 rounded-lg bg-[#191922] border border-zinc-700 text-sm" required minLength={3} />
        <button type="submit" disabled={loading} className="px-5 py-2.5 rounded-lg bg-purple-600 text-sm font-medium">{loading ? 'Generating...' : 'Generate'}</button>
      </form>
      {msg && <div className="mt-4 p-3 rounded-lg bg-red-950/60 border border-red-800 text-sm text-red-200 flex items-center justify-between gap-3"><span>{msg}</span>{canRetry && <button type="button" onClick={(e) => generate(e as unknown as React.FormEvent)} disabled={loading} className="px-2 py-1 border border-red-700 rounded">Retry</button>}</div>}
      <div className="mt-6 grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {items.map((it) => (
          <div key={it.id} className="rounded-xl bg-[#191922] border border-zinc-800 overflow-hidden">
            {it.image_url && <img src={it.image_url} alt={it.prompt} className="w-full h-56 object-cover" />}
            <div className="p-3 text-xs text-zinc-300">{it.prompt}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
