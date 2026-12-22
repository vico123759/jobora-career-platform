import { useEffect, useState } from 'react';
import { apiFetch } from '../lib/api';
import { Trash2 } from 'lucide-react';

interface EventItem { id: number; title: string; event_type: string; start_time: string; notes?: string; }

export function CalendarPage() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [form, setForm] = useState({ title: '', event_type: 'interview', start_time: '', notes: '' });
  const [err, setErr] = useState<string | null>(null);

  const load = () => apiFetch<EventItem[]>('/calendar').then(setEvents).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/calendar', { method: 'POST', body: JSON.stringify(form) });
      setForm({ title: '', event_type: 'interview', start_time: '', notes: '' });
      load();
    } catch (error: any) { setErr(error.message); }
  };

  const del = async (id: number) => {
    await apiFetch(`/calendar/${id}`, { method: 'DELETE' });
    setEvents((prev) => prev.filter((x) => x.id !== id));
  };

  return (
    <div>
      <h1 className="text-3xl font-bold">Calendar</h1>
      <form onSubmit={add} className="mt-5 p-4 rounded-xl bg-[#191922] border border-zinc-800 grid sm:grid-cols-4 gap-2">
        <input required placeholder="Event title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
        <select value={form.event_type} onChange={(e) => setForm({ ...form, event_type: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm">
          <option value="interview">Interview</option>
          <option value="deadline">Deadline</option>
          <option value="follow_up">Follow-up</option>
          <option value="study">Study</option>
        </select>
        <input required type="datetime-local" value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} className="px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
        <button type="submit" className="px-4 py-2 rounded-lg bg-purple-600 text-sm font-medium">Add Event</button>
      </form>
      {err && <div className="mt-3 text-sm text-red-300">{err}</div>}
      <div className="mt-5 space-y-2">
        {events.map((ev) => (
          <div key={ev.id} className="p-3 rounded-xl bg-[#191922] border border-zinc-800 flex justify-between items-center text-sm">
            <div>
              <div className="font-semibold">{ev.title}</div>
              <div className="text-xs text-zinc-400">{ev.event_type} · {new Date(ev.start_time).toLocaleString()}</div>
            </div>
            <button onClick={() => del(ev.id)} className="text-zinc-500 hover:text-red-400"><Trash2 className="w-4 h-4" /></button>
          </div>
        ))}
      </div>
    </div>
  );
}
