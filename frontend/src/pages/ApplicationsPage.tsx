import { useEffect, useState } from 'react';
import { apiFetch } from '../lib/api';
import { Plus, Download, Trash2, ArrowRight } from 'lucide-react';

interface Application {
  id: number;
  company_name: string;
  job_title: string;
  status: string;
  location?: string;
  salary_info?: string;
  job_url?: string;
  platform?: string;
  notes?: string;
  updated_at: string;
}

const STATUSES = ['interested', 'saved', 'applied', 'assessment', 'interviewing', 'offer', 'rejected', 'withdrawn'];

export function ApplicationsPage() {
  const [apps, setApps] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<'kanban' | 'list'>('kanban');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ company_name: '', job_title: '', status: 'saved', location: '', salary_info: '', job_url: '', notes: '' });

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<Application[]>('/applications');
      setApps(data);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/applications', { method: 'POST', body: JSON.stringify(form) });
      setForm({ company_name: '', job_title: '', status: 'saved', location: '', salary_info: '', job_url: '', notes: '' });
      setShowForm(false);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const moveStatus = async (id: number, newStatus: string) => {
    try {
      await apiFetch(`/applications/${id}`, { method: 'PATCH', body: JSON.stringify({ status: newStatus }) });
      setApps((prev) => prev.map((a) => (a.id === id ? { ...a, status: newStatus } : a)));
    } catch (e: any) {
      setError(e.message);
    }
  };

  const remove = async (id: number) => {
    if (!confirm('Delete this application permanently?')) return;
    try {
      await apiFetch(`/applications/${id}`, { method: 'DELETE' });
      setApps((prev) => prev.filter((a) => a.id !== id));
    } catch (e: any) {
      setError(e.message);
    }
  };

  const exportCsv = () => {
    const token = localStorage.getItem('jobora_token');
    const base = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
    fetch(`${base}/applications/export/csv`, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
      .then((r) => r.blob())
      .then((blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'jobora_applications.csv';
        a.click();
      });
  };

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <div>
          <h1 className="text-3xl font-bold">My Applications</h1>
          <p className="text-zinc-400 text-sm">Track every opportunity across your pipeline. Persisted in PostgreSQL.</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setView(view === 'kanban' ? 'list' : 'kanban')} className="px-3 py-2 rounded-lg border border-zinc-700 text-sm hover:bg-zinc-800">
            {view === 'kanban' ? 'List View' : 'Kanban View'}
          </button>
          <button onClick={exportCsv} className="px-3 py-2 rounded-lg border border-zinc-700 text-sm hover:bg-zinc-800 flex items-center gap-2">
            <Download className="w-4 h-4" /> Export CSV
          </button>
          <button onClick={() => setShowForm(!showForm)} className="px-4 py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-sm font-medium flex items-center gap-2">
            <Plus className="w-4 h-4" /> Add Application
          </button>
        </div>
      </div>

      {error && <div className="mb-4 p-3 rounded-lg bg-red-950/60 border border-red-800 text-red-200 text-sm">{error}</div>}

      {showForm && (
        <form onSubmit={handleCreate} className="mb-6 p-5 rounded-xl bg-[#191922] border border-zinc-800 grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          <input required placeholder="Company name *" value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
          <input required placeholder="Job title *" value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
          <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm">
            {STATUSES.map((s) => <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>)}
          </select>
          <input placeholder="Location (e.g. Remote, Lagos)" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
          <input placeholder="Salary (leave blank if unknown)" value={form.salary_info} onChange={(e) => setForm({ ...form, salary_info: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
          <input placeholder="Job URL" value={form.job_url} onChange={(e) => setForm({ ...form, job_url: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
          <button type="submit" className="sm:col-span-2 lg:col-span-3 py-2 rounded-lg bg-purple-600 hover:bg-purple-500 font-medium text-sm">Save Application</button>
        </form>
      )}

      {loading ? (
        <p className="text-zinc-400 text-sm">Loading applications...</p>
      ) : apps.length === 0 ? (
        <div className="p-8 rounded-xl border border-zinc-800 bg-[#191922] text-center text-zinc-400">
          No applications yet. Click <strong>Add Application</strong> above to start tracking.
        </div>
      ) : view === 'kanban' ? (
        <div className="flex gap-4 overflow-x-auto pb-4">
          {STATUSES.map((st) => {
            const colApps = apps.filter((a) => a.status === st);
            return (
              <div key={st} className="min-w-[260px] flex-1 bg-[#191922] border border-zinc-800 rounded-xl p-3">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-semibold uppercase tracking-wider text-purple-300">{st}</span>
                  <span className="text-xs bg-zinc-800 px-2 py-0.5 rounded-full">{colApps.length}</span>
                </div>
                <div className="space-y-2">
                  {colApps.map((a) => {
                    const nextIdx = STATUSES.indexOf(st) + 1;
                    return (
                      <div key={a.id} className="p-3 rounded-lg bg-[#111116] border border-zinc-800 text-sm">
                        <div className="font-semibold">{a.job_title}</div>
                        <div className="text-xs text-zinc-400">{a.company_name}</div>
                        {a.location && <div className="text-xs text-zinc-500 mt-1">{a.location}</div>}
                        <div className="flex items-center justify-between mt-3 pt-2 border-t border-zinc-800">
                          <button onClick={() => remove(a.id)} className="text-zinc-500 hover:text-red-400" aria-label="Delete">
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                          {nextIdx < STATUSES.length && (
                            <button onClick={() => moveStatus(a.id, STATUSES[nextIdx])} className="text-xs text-purple-400 hover:text-purple-300 flex items-center gap-1">
                              Move to {STATUSES[nextIdx]} <ArrowRight className="w-3 h-3" />
                            </button>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-zinc-800 bg-[#191922]">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#111116] text-zinc-400 text-xs uppercase">
              <tr>
                <th className="p-3">Role</th>
                <th className="p-3">Company</th>
                <th className="p-3">Status</th>
                <th className="p-3">Location</th>
                <th className="p-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {apps.map((a) => (
                <tr key={a.id} className="border-t border-zinc-800">
                  <td className="p-3 font-medium">{a.job_title}</td>
                  <td className="p-3 text-zinc-300">{a.company_name}</td>
                  <td className="p-3">
                    <select value={a.status} onChange={(e) => moveStatus(a.id, e.target.value)} className="bg-[#111116] border border-zinc-700 rounded px-2 py-1 text-xs">
                      {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </td>
                  <td className="p-3 text-zinc-400">{a.location || '—'}</td>
                  <td className="p-3">
                    <button onClick={() => remove(a.id)} className="text-zinc-500 hover:text-red-400"><Trash2 className="w-4 h-4" /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
