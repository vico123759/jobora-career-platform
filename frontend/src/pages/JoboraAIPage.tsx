import { useState } from 'react';
import { apiStream } from '../lib/api';
import { Send, Sparkles, Copy, Check } from 'lucide-react';

const MODES = [
  { id: 'assistant', label: 'General Career' },
  { id: 'scout', label: 'Job Scouting' },
  { id: 'prep', label: 'Application Prep' },
  { id: 'interview', label: 'Mock Interview' },
  { id: 'insights', label: 'Tracker Insights' },
];

export function JoboraAIPage() {
  const [mode, setMode] = useState('assistant');
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<{ role: 'user' | 'assistant' | 'error'; text: string }[]>([]);
  const [loading, setLoading] = useState(false);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const text = input.trim();
    setInput('');
    const history = messages
      .filter((message) => message.role === 'user' || message.role === 'assistant')
      .slice(-12)
      .map((message) => ({ role: message.role, text: message.text.slice(0, 4000) }));
    setMessages((m) => [...m, { role: 'user', text }, { role: 'assistant', text: '' }]);
    setLoading(true);
    try {
      await apiStream('/ai/chat', { message: text, mode, history, stream: true }, (chunk) => {
        setMessages((m) => {
          const updated = [...m];
          const last = updated[updated.length - 1];
          if (last?.role === 'assistant') updated[updated.length - 1] = { ...last, text: last.text + chunk };
          return updated;
        });
      });
    } catch (err: any) {
      setMessages((m) => {
        const updated = [...m];
        if (updated[updated.length - 1]?.role === 'assistant' && !updated[updated.length - 1].text) {
          updated[updated.length - 1] = { role: 'error', text: err.message };
        } else {
          updated.push({ role: 'error', text: err.message });
        }
        return updated;
      });
    } finally {
      setLoading(false);
    }
  };

  const copyText = (text: string, idx: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIdx(idx);
    setTimeout(() => setCopiedIdx(null), 1500);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-140px)]">
      <div className="mb-4">
        <h1 className="text-3xl font-bold flex items-center gap-2"><Sparkles className="w-7 h-7 text-purple-400" /> Jobora AI</h1>
        <p className="text-zinc-400 text-sm">Powered by Gemini via your secure backend. Never fabricates fake AI replies.</p>
        <div className="flex flex-wrap gap-2 mt-3">
          {MODES.map((m) => (
            <button key={m.id} onClick={() => setMode(m.id)} className={`px-3 py-1.5 rounded-lg text-xs font-medium border ${mode === m.id ? 'bg-purple-600 border-purple-500 text-white' : 'border-zinc-700 text-zinc-300 hover:bg-zinc-800'}`}>
              {m.label}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto rounded-xl border border-zinc-800 bg-[#191922] p-4 space-y-3">
        {messages.length === 0 && (
          <div className="text-sm text-zinc-500 text-center py-12">
            Ask Jobora AI to prep an interview, draft tailored bullets from your CV, or analyze your tracker.
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`p-3 rounded-xl text-sm max-w-3xl relative group ${
            m.role === 'user' ? 'bg-purple-600 text-white ml-auto' :
            m.role === 'error' ? 'bg-red-950/70 border border-red-800 text-red-200' :
            'bg-[#111116] border border-zinc-800 text-zinc-200'
          }`}>
            <div className="whitespace-pre-wrap">{m.text}</div>
            {m.role === 'assistant' && (
              <button onClick={() => copyText(m.text, i)} className="absolute top-2 right-2 text-zinc-400 hover:text-white" aria-label="Copy response">
                {copiedIdx === i ? <Check className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4" />}
              </button>
            )}
          </div>
        ))}
        {loading && <div className="text-xs text-purple-400 animate-pulse">Jobora AI is thinking...</div>}
      </div>

      <form onSubmit={send} className="mt-3 flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={`Message Jobora AI (${mode} mode)...`}
          className="flex-1 px-4 py-3 rounded-xl bg-[#191922] border border-zinc-700 text-sm focus:outline-none focus:border-purple-500"
        />
        <button type="submit" disabled={loading} className="px-5 py-3 rounded-xl bg-purple-600 hover:bg-purple-500 text-white flex items-center gap-2 disabled:opacity-50">
          <Send className="w-4 h-4" /> Send
        </button>
      </form>
    </div>
  );
}
