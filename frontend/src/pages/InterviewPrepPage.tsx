import { useState } from 'react';
import { ApiError, apiFetch } from '../lib/api';
import { MessageSquare } from 'lucide-react';
import { MarkdownRenderer } from '../components/MarkdownRenderer';

const TRACKS = ['Screening Interview', 'Technical Backend (SQL/Python)', 'System Design', 'Behavioural (STAR)'];

export function InterviewPrepPage() {
  const [track, setTrack] = useState(TRACKS[0]);
  const [role, setRole] = useState('Junior Backend Engineer');
  const [answer, setAnswer] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [canRetry, setCanRetry] = useState(false);

  const askFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const prompt = `Conduct a ${track} evaluation for a ${role} role. Candidate response: "${answer}". Score strictly on Strengths, Weaknesses, Technical Accuracy, Communication, and suggest a stronger sample answer.`;
      const res = await apiFetch<{ reply: string }>('/ai/chat', {
        method: 'POST',
        body: JSON.stringify({ message: prompt, mode: 'interview' }),
      });
      if (!res || typeof res.reply !== 'string' || !res.reply.trim()) {
        setFeedback('The service returned no evaluation response. Please retry.');
        setCanRetry(true);
        return;
      }
      setFeedback(res.reply);
      setCanRetry(false);
    } catch (err: any) {
      setFeedback(`Note: ${err.message}`);
      setCanRetry(err instanceof ApiError && err.retryable);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Interview Preparation</h1>
        <p className="text-sm text-zinc-400 mt-1">Practice realistic interviews with transparent rubric feedback. Voice interviews are coming soon.</p>
      </div>
      <p className="text-sm text-zinc-300">Choose an interview type, enter the role, then paste your answer.</p>
      <form onSubmit={askFeedback} className="p-5 rounded-xl bg-[#191922] border border-zinc-800 space-y-4">
        <div className="grid sm:grid-cols-2 gap-3">
          <select value={track} onChange={(e) => setTrack(e.target.value)} className="px-3 py-2.5 rounded-lg bg-[#111116] border border-zinc-700 text-sm">
            {TRACKS.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <input value={role} onChange={(e) => setRole(e.target.value)} placeholder="Target role" className="px-3 py-2.5 rounded-lg bg-[#111116] border border-zinc-700 text-sm" />
        </div>
        <textarea
          rows={5}
          required
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          placeholder="Paste your interview answer or ask for a practice question..."
          className="w-full p-3 rounded-lg bg-[#111116] border border-zinc-700 text-sm"
        />
        <div className="space-y-2">
          <button type="submit" disabled={loading || !answer.trim()} className="px-5 py-2.5 rounded-lg bg-purple-600 hover:bg-purple-500 disabled:cursor-not-allowed disabled:opacity-50 text-sm font-medium flex items-center gap-2">
            <MessageSquare className="w-4 h-4" /> {loading ? 'Evaluating...' : 'Evaluate Response'}
          </button>
          {!answer.trim() && <p className="text-xs text-zinc-400">Paste an answer to enable evaluation.</p>}
        </div>
      </form>
      {loading && <p className="text-xs text-purple-300" role="status">Updating evaluation…</p>}
      {feedback && (
        <div className="p-5 rounded-xl bg-[#191922] border border-zinc-800 text-sm text-zinc-200">
          <MarkdownRenderer content={feedback} />
          {canRetry && <button type="button" onClick={(e) => askFeedback(e as unknown as React.FormEvent)} disabled={loading} className="mt-3 px-3 py-1.5 rounded border border-zinc-600 text-xs">Retry</button>}
        </div>
      )}
    </div>
  );
}
