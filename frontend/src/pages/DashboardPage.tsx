import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiFetch } from '../lib/api';

interface DashboardData {
  totals: {
    total_applications: number;
    saved: number;
    applied: number;
    interviews: number;
    offers: number;
    rejected: number;
    pending: number;
    interview_conversion_rate: number;
    completed_lessons: number;
  };
  status_distribution: Record<string, number>;
  upcoming_events: { id: number; title: string; event_type: string; start_time: string }[];
}

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<DashboardData>('/dashboard')
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="p-6 rounded-xl bg-[#191922] border border-zinc-800">
        <h1 className="text-2xl font-bold mb-2">Dashboard</h1>
        <p className="text-sm text-red-300 mb-4">{error}</p>
        <Link to="/auth" className="px-4 py-2 rounded-lg bg-purple-600 text-sm font-medium">Sign In</Link>
      </div>
    );
  }

  if (!data) return <p className="text-sm text-zinc-400">Loading real metrics from PostgreSQL...</p>;

  const t = data.totals;
  const cards = [
    { label: 'Total Applications', value: t.total_applications },
    { label: 'Saved', value: t.saved },
    { label: 'Applied', value: t.applied },
    { label: 'Pending', value: t.pending },
    { label: 'Interviews', value: t.interviews },
    { label: 'Offers', value: t.offers },
    { label: 'Conversion Rate', value: `${t.interview_conversion_rate}%` },
    { label: 'Lessons Completed', value: t.completed_lessons },
  ];

  return (
    <div>
      <h1 className="text-3xl font-bold">Dashboard</h1>
      <p className="text-sm text-zinc-400 mt-1">All numbers are computed directly from your PostgreSQL records.</p>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mt-6">
        {cards.map((c) => (
          <div key={c.label} className="p-4 rounded-xl bg-[#191922] border border-zinc-800">
            <div className="text-xs text-zinc-400">{c.label}</div>
            <div className="text-2xl font-bold mt-1 text-purple-300">{c.value}</div>
          </div>
        ))}
      </div>

      <div className="mt-6 grid md:grid-cols-2 gap-4">
        <div className="p-5 rounded-xl bg-[#191922] border border-zinc-800">
          <h2 className="font-semibold mb-3">Upcoming Events</h2>
          {data.upcoming_events.length === 0 ? (
            <p className="text-sm text-zinc-500">No upcoming events yet. Add one in Calendar.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {data.upcoming_events.map((e) => (
                <li key={e.id} className="p-2.5 rounded bg-[#111116] border border-zinc-800 flex justify-between">
                  <span>{e.title}</span>
                  <span className="text-xs text-zinc-400">{new Date(e.start_time).toLocaleDateString()}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="p-5 rounded-xl bg-[#191922] border border-zinc-800">
          <h2 className="font-semibold mb-3">Quick Actions</h2>
          <div className="flex flex-wrap gap-2">
            <Link to="/applications" className="px-3 py-2 rounded-lg bg-purple-600 text-xs font-medium">Add Application</Link>
            <Link to="/discover" className="px-3 py-2 rounded-lg border border-zinc-700 text-xs">Discover Jobs</Link>
            <Link to="/ai" className="px-3 py-2 rounded-lg border border-zinc-700 text-xs">Open Jobora AI</Link>
            <Link to="/study" className="px-3 py-2 rounded-lg border border-zinc-700 text-xs">Continue Studying</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
