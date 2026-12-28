import { useState } from 'react';
import { apiFetch } from '../lib/api';
import { Search, BookmarkPlus, ExternalLink } from 'lucide-react';
import './DiscoverJobsPage.css';

interface JobItem {
  id: number;
  title: string;
  company_name: string;
  location?: string;
  work_arrangement?: string;
  salary_info?: string;
  source_platform: string;
  source_slug?: string;
  apply_url: string;
  attribution_text?: string;
  attribution_url?: string;
  posted_date?: string;
  eligibility_notes?: string;
}

export function DiscoverJobsPage() {
  const [q, setQ] = useState('');
  const [location, setLocation] = useState('');
  const [results, setResults] = useState<JobItem[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const search = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!q.trim() && !location.trim()) {
      setNotice('Enter a job title, company, or location to search.');
      return;
    }
    setLoading(true);
    setNotice(null);
    try {
      const params = new URLSearchParams();
      if (q) params.set('query', q);
      if (location) params.set('location', location);

      const res = await apiFetch<{ count: number; jobs: any[]; sources: Record<string, any>; attributions: any[] }>(
        `/jobs/search?${params.toString()}`
      );

      const mapped: JobItem[] = (res.jobs || []).map((job, idx) => ({
        id: idx + 1,
        title: job.title,
        company_name: job.company_name,
        location: job.location || 'Remote',
        work_arrangement: job.work_arrangement,
        salary_info: job.salary_info,
        source_platform: job.source_platform || 'Unknown',
        source_slug: job.source_slug,
        apply_url: job.apply_url || job.apply_link,
        attribution_text: job.attribution_text,
        attribution_url: job.attribution_url,
        posted_date: job.posted_date,
        eligibility_notes: job.eligibility_notes,
      }));

      setResults(mapped);
      setNotice(
        mapped.length
          ? `Found ${mapped.length} live jobs from ${Object.keys(res.sources || {}).join(', ')}.`
          : 'No matching jobs found. Try a broader keyword like "software" or "remote".'
      );
    } catch (err: any) {
      setNotice(err.message);
    } finally {
      setLoading(false);
    }
  };

  const saveJob = async (job: JobItem) => {
    try {
      await apiFetch('/applications', {
        method: 'POST',
        body: JSON.stringify({
          company_name: job.company_name,
          job_title: job.title,
          status: 'saved',
          location: job.location,
          salary_info: job.salary_info,
          job_url: job.apply_url,
          platform: job.source_platform,
          eligibility_notes: job.eligibility_notes,
        }),
      });
      setNotice(`Saved "${job.title}" to My Applications.`);
    } catch (err: any) {
      setNotice(err.message);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold">Discover Jobs</h1>
      <p className="text-sm text-zinc-400 mt-1">Multi-source job discovery with source attribution. Results come from Arbeitnow, Jobicy, and RemoteOK.</p>
      <form onSubmit={search} className="discover-job-search mt-5 flex flex-wrap gap-2">
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Job title or company..." className="flex-1 min-w-[200px] px-3 py-2.5 rounded-lg bg-[#191922] border border-zinc-700 text-sm" />
        <input value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Location (e.g. Lagos)" className="px-3 py-2.5 rounded-lg bg-[#191922] border border-zinc-700 text-sm" />
        <button type="submit" disabled={loading} className="px-5 py-2.5 rounded-lg bg-[#3DFFB0] hover:bg-[#2ecc8a] text-[#0A0F0D] text-sm font-medium flex items-center justify-center gap-2">
          <Search className="w-4 h-4" /> Search
        </button>
      </form>
      {notice && <div className="mt-4 p-3 rounded-lg bg-[#191922] border border-zinc-700 text-sm text-zinc-300">{notice}</div>}
      <div className="mt-5 space-y-3">
        {results.map((job) => (
          <div key={job.id} className="p-4 rounded-xl bg-[#191922] border border-zinc-800 flex flex-wrap justify-between items-center gap-3">
            <div>
              <div className="font-semibold">{job.title}</div>
              <div className="text-sm text-zinc-400">{job.company_name} · {job.location || 'Unspecified'} · {job.work_arrangement || 'Remote'}</div>
              {job.source_platform && (
                <span className="text-xs px-2 py-1 rounded-full bg-[#0A0F0D] text-[#3DFFB0] border border-[#3DFFB0]/30">
                  {job.source_platform}
                </span>
              )}
              {job.salary_info && <div className="text-xs text-[#3DFFB0]/80 mt-1">{job.salary_info}</div>}
            </div>
            <div className="flex gap-2">
              <a href={job.apply_url} target="_blank" rel="noreferrer" className="px-3 py-1.5 rounded-lg border border-zinc-700 text-xs flex items-center gap-1">
                <ExternalLink className="w-3 h-3" /> Apply
              </a>
              {job.attribution_url && (
                <a href={job.attribution_url} target="_blank" rel="noreferrer" className="px-3 py-1.5 rounded-lg border border-[#3DFFB0]/30 text-[#3DFFB0] text-xs flex items-center gap-1">
                  {job.attribution_text || 'Source'}
                </a>
              )}
              <button onClick={() => saveJob(job)} className="px-3 py-1.5 rounded-lg bg-[#3DFFB0] text-[#0A0F0D] text-xs font-medium flex items-center gap-1">
                <BookmarkPlus className="w-3.5 h-3.5" /> Save
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}