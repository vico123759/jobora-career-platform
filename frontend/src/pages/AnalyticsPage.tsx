import { useEffect, useState } from 'react';
import { apiFetch } from '../lib/api';

interface DashData {
  totals: { total_applications: number; interviews: number; offers: number; interview_conversion_rate: number; completed_lessons: number };
  status_distribution: Record<string, number>;
}

export function AnalyticsPage() {
  const [data, setData] = useState<DashData | null>(null);
  useEffect(() => { apiFetch<DashData>('/dashboard').then(setData).catch(() => {}); }, []);

  if (!data) return <p className="text-sm text-zinc-400">Sign in to view real analytics.</p>;
  const total = data.totals.total_applications || 1;

  return (
    <div>
      <h1 className="text-3xl font-bold">Analytics</h1>
      <p className="text-sm text-zinc-400 mt-1">Status distribution calculated strictly from your real records.</p>
      <div className="mt-6 p-5 rounded-xl bg-[#191922] border border-zinc-800 space-y-3">
        {Object.entries(data.status_distribution).length === 0 ? (
          <p className="text-sm text-zinc-500">No applications recorded yet.</p>
        ) : (
          Object.entries(data.status_distribution).map(([status, count]) => (
            <div key={status}>
              <div className="flex justify-between text-xs mb-1">
                <span className="uppercase">{status}</span>
                <span>{count}</span>
              </div>
              <div className="h-2.5 bg-zinc-800 rounded-full overflow-hidden">
                <div className="h-full bg-purple-500" style={{ width: `${Math.round((count / total) * 100)}%` }} />
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
