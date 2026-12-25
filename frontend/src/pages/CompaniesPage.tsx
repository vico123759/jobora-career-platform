import { useEffect, useRef, useState } from 'react';
import { apiFetch } from '../lib/api';
import { Trash2 } from 'lucide-react';

interface Company { id: number; name: string; website?: string; location?: string; industry?: string; notes?: string; }

export function CompaniesPage() {
  const [items, setItems] = useState<Company[]>([]);
  const [form, setForm] = useState({ name: '', website: '', location: '', industry: '' });
  const firstCompanyFieldRef = useRef<HTMLInputElement>(null);

  const load = () => apiFetch<Company[]>('/companies').then(setItems).catch(() => {});
  useEffect(() => { load(); }, []);

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch('/companies', { method: 'POST', body: JSON.stringify(form) });
    setForm({ name: '', website: '', location: '', industry: '' });
    load();
  };

  const del = async (id: number) => {
    await apiFetch(`/companies/${id}`, { method: 'DELETE' });
    setItems((prev) => prev.filter((c) => c.id !== id));
  };

  const focusFirstCompanyField = () => {
    firstCompanyFieldRef.current?.focus();
  };

  return (
    <div>
      <h1 className="text-3xl font-bold">Companies</h1>
      <p className="text-sm text-zinc-400 mt-1">Track the companies you're interested in and keep notes on each one.</p>
      <form onSubmit={add} className="mt-5 p-4 rounded-xl bg-[#191922] border border-zinc-800 grid sm:grid-cols-5 gap-2">
        <input ref={firstCompanyFieldRef} required placeholder="Company name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
        <input placeholder="Website" value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
        <input placeholder="Location" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
        <input placeholder="Industry" value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
        <button type="submit" className="px-4 py-2 rounded-lg bg-purple-600 text-sm font-medium">Add Company</button>
      </form>
      {items.length === 0 && (
        <div className="mt-5 p-6 rounded-xl border border-dashed border-zinc-700 text-center">
          <p className="text-sm text-zinc-300">No companies added yet.</p>
          <button type="button" onClick={focusFirstCompanyField} className="mt-3 px-4 py-2 rounded-lg bg-purple-600 text-sm font-medium">
            Add your first company
          </button>
        </div>
      )}
      <div className="mt-5 grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {items.map((c) => (
          <div key={c.id} className="p-4 rounded-xl bg-[#191922] border border-zinc-800 flex justify-between items-start">
            <div>
              <div className="font-semibold">{c.name}</div>
              <div className="text-xs text-zinc-400">{c.industry || '—'} · {c.location || '—'}</div>
              {c.website && <a href={c.website} target="_blank" rel="noreferrer" className="text-xs text-purple-400 hover:underline">{c.website}</a>}
            </div>
            <button onClick={() => del(c.id)} className="text-zinc-500 hover:text-red-400"><Trash2 className="w-4 h-4" /></button>
          </div>
        ))}
      </div>
    </div>
  );
}
