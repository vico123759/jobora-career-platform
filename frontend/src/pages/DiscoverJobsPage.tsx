import { useState } from 'react';
import { apiFetch } from '../lib/api';
import { Search, BookmarkPlus, RefreshCw, ExternalLink } from 'lucide-react';
import './DiscoverJobsPage.css';

interface JobItem {
  id: number;
  title: string;
  company_name: string;
  location?: string;
  work_arrangement?: string;
  salary_info?: string;
  source_slug?: string;
  source_platform: string;
  apply_url: string;
  attribution_text?: string;
  attribution_url?: string;
  description?: string;
  posted_date?: string;
  eligibility_notes?: string;
}

interface AttributionItem {
  platform: string;
  text: string;
  url?: string;
}

interface SearchResponse {
  count: number;
  jobs: any[];
  cache_hit?: boolean;
  stale_fallback?: boolean;
  attributions?: AttributionItem[];
}

export function DiscoverJobsPage() {
  const [q, setQ] = useState('');
  const [location, setLocation] = useState('');
  const [source, setSource] = useState('');
  const [workMode, setWorkMode] = useState('');
  const [results, setResults] = useState<JobItem[]>([]);
  const [attributions, setAttributions] = useState<AttributionItem[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const runSearch = async (refresh = false) => {
    if (!q.trim() && !location.trim() && workMode !== 'remote') {
      setNotice('Enter a job title, company, or location to search.');
      return;
    }
    setLoading(true);
    setNotice(null);
    try {
      const params = new URLSearchParams();
      if (q.trim()) params.set('query', q.trim());
      if (location.trim()) params.set('location', location.trim());
      if (source) params.set('sources', source);
      if (workMode) params.set('work_arrangement', workMode);
      if (workMode === 'remote') params.set('remote_only', 'true');
      if (refresh) params.set('refresh', 'true');

      const res = await apiFetch<SearchResponse>(`/jobs/search?${params.toString()}`);

      const mapped: JobItem[] = (res.jobs || []).map((job, idx) => ({
        id: job.id || idx + 1,
        title: job.title,
        company_name: job.company_name || job.company,
        location: job.location || (job.remote ? 'Remote' : 'Unspecified'),
        work_arrangement: job.work_arrangement || (job.remote ? 'remote' : 'onsite'),
        salary_info: job.salary_info || undefined,
        source_slug: job.source_slug,
        source_platform: job.source_platform || 'Arbeitnow',
        apply_url: job.apply_url || job.apply_link,
        attribution_text: job.attribution_text,
        attribution_url: job.attribution_url,
        description: job.description || undefined,
        posted_date: job.posted_date || undefined,
      }));

      setResults(mapped);
      setAttributions(res.attributions || []);

      if (!mapped.length) {
        setNotice('No matching jobs found. Try a broader keyword like "software" or "remote".');
      } else {
        const modeLabel = res.stale_fallback
          ? 'stale cache fallback'
          : res.cache_hit
            ? 'cached'
            : 'live';
        setNotice(`Found ${mapped.length} deduplicated jobs (${modeLabel}).`);
      }
    } catch (err: any) {
      setNotice(err.message);
    } finally {
      setLoading(false);
    }
  };

  const search = async (e: React.FormEvent) => {
    e.preventDefault();
    await runSearch(false);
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
      <p className="text-sm text-zinc-400 mt-1">
        Aggregated from Arbeitnow, Jobicy, and RemoteOK with deduplication and source attribution.
      </p>

      <form onSubmit={search} className="discover-job-search mt-5 flex flex-wrap gap-2">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Job title or company..."
          className="flex-1 min-w-[200px] px-3 py-2.5 rounded-lg bg-[#191922] border border-zinc-700 text-sm"
        />
        <input
          value={location}
          onChange={(e) => setLocation(e.target.value)}
          placeholder="Location (e.g. Remote, Lagos)"
          className="px-3 py-2.5 rounded-lg bg-[#191922] border border-zinc-700 text-sm"
        />
        <select
          value={source}
          onChange={(e) => setSource(e.target.value)}
          aria-label="Job source"
          className="px-3 py-2.5 rounded-lg bg-[#191922] border border-zinc-700 text-sm"
        >
          <option value="">All sources</option>
          <option value="arbeitnow">Arbeitnow</option>
          <option value="jobicy">Jobicy</option>
          <option value="remoteok">RemoteOK</option>
        </select>
        <select
          value={workMode}
          onChange={(e) => setWorkMode(e.target.value)}
          aria-label="Work mode"
          className="px-3 py-2.5 rounded-lg bg-[#191922] border border-zinc-700 text-sm"
        >
          <option value="">Any mode</option>
          <option value="remote">Remote</option>
          <option value="hybrid">Hybrid</option>
          <option value="onsite">On-site</option>
        </select>
        <button
          type="submit"
          disabled={loading}
          className="discover-job-search-button px-5 py-2.5 rounded-lg bg-purple-600 hover:bg-purple-500 text-sm font-medium flex items-center justify-center gap-2"
        >
          <Search className="w-4 h-4" /> Search
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => runSearch(true)}
          title="Bypass cache and fetch fresh listings"
          className="px-3 py-2.5 rounded-lg border border-zinc-700 hover:border-purple-500 text-sm flex items-center justify-center gap-1.5"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} /> Refresh
        </button>
      </form>

      {notice && (
        <div className="mt-4 p-3 rounded-lg bg-[#191922] border border-zinc-700 text-sm text-zinc-300">
          {notice}
        </div>
      )}

      {attributions.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-zinc-400">
          <span>Sources:</span>
          {attributions.map((attr) =>
            attr.url ? (
              <a
                key={attr.platform}
                href={attr.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md border border-zinc-700 hover:border-purple-500 text-purple-300"
              >
                {attr.text} <ExternalLink className="w-3 h-3" />
              </a>
            ) : (
              <span key={attr.platform} className="px-2 py-0.5 rounded-md border border-zinc-700">
                {attr.text}
              </span>
            )
          )}
        </div>
      )}

      <div className="mt-5 space-y-3">
        {results.map((job) => (
          <div
            key={job.id}
            className="p-4 rounded-xl bg-[#191922] border border-zinc-800 flex flex-wrap justify-between items-start gap-3"
          >
            <div className="min-w-0 flex-1">
              <div className="font-semibold">{job.title}</div>
              <div className="text-sm text-zinc-400 mt-0.5">
                {job.company_name} · {job.location || 'Unspecified'} ·{' '}
                <span className="capitalize">{job.work_arrangement || 'unknown'}</span>
                {job.posted_date ? ` · ${job.posted_date}` : ''}
              </div>
              {job.salary_info && (
                <div className="text-xs text-purple-300 mt-1">{job.salary_info}</div>
              )}
              {job.description && (
                <p className="text-xs text-zinc-400 mt-2 line-clamp-2">{job.description}</p>
              )}
              <div className="mt-2">
                {job.attribution_url ? (
                  <a
                    href={job.attribution_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs text-purple-300 hover:underline"
                  >
                    {job.attribution_text || `Via ${job.source_platform}`}
                    <ExternalLink className="w-3 h-3" />
                  </a>
                ) : (
                  <span className="text-xs text-zinc-500">
                    {job.attribution_text || `Via ${job.source_platform}`}
                  </span>
                )}
              </div>
            </div>
            <div className="flex gap-2 shrink-0">
              <a
                href={job.apply_url}
                target="_blank"
                rel="noreferrer"
                className="px-3 py-1.5 rounded-lg border border-zinc-700 text-xs"
              >
                Apply
              </a>
              <button
                onClick={() => saveJob(job)}
                className="px-3 py-1.5 rounded-lg bg-purple-600 text-xs flex items-center gap-1"
              >
                <BookmarkPlus className="w-3.5 h-3.5" /> Save
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
