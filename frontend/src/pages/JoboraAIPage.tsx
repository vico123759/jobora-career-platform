import { useEffect, useRef, useState } from 'react';
import { ApiError, apiStream } from '../lib/api';
import { Send, Sparkles, Copy, Check } from 'lucide-react';
import { MarkdownRenderer } from '../components/MarkdownRenderer';
import './JoboraAIPage.css';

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
  const [busyNotice, setBusyNotice] = useState(false);
  const [lastPrompt, setLastPrompt] = useState('');
  const activeRequest = useRef<AbortController | null>(null);

  useEffect(() => () => activeRequest.current?.abort(), []);

  const compactHistory = (items: typeof messages) => items
    .filter((message) => message.role === 'user' || message.role === 'assistant')
    .slice(-6)
    .map((message) => ({ role: message.role, text: message.text.slice(0, 1500) }));

  const streamText = (onText: (text: string) => void) => {
    let pending = '';
    let frame = 0;
    return (text: string) => {
      pending += text;
      if (frame) return;
      frame = window.requestAnimationFrame(() => {
        frame = 0;
        const chunk = pending;
        pending = '';
        if (chunk) onText(chunk);
      });
    };
  };

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const text = input.trim();
    setInput('');
    setLastPrompt(text);
    setBusyNotice(false);
    const history = compactHistory(messages);
    setMessages((m) => [...m, { role: 'user', text }, { role: 'assistant', text: '' }]);
    setLoading(true);
    activeRequest.current?.abort();
    activeRequest.current = new AbortController();
    try {
      const appendChunk = streamText((chunk) => {
        setMessages((m) => {
          const updated = [...m];
          const last = updated[updated.length - 1];
          if (last?.role === 'assistant') updated[updated.length - 1] = { ...last, text: last.text + chunk };
          return updated;
        });
      });
      await apiStream('/ai/chat', { message: text, mode, history, stream: true }, appendChunk, activeRequest.current.signal);
    } catch (err: any) {
      const busy = err instanceof ApiError && (err.status === 503 || err.status === 429 || err.code === 'UNAVAILABLE');
      setBusyNotice(busy);
      setMessages((m) => {
        const updated = [...m];
        if (updated[updated.length - 1]?.role === 'assistant' && !updated[updated.length - 1].text) {
          updated[updated.length - 1] = { role: 'error', text: busy ? 'Gemini is busy right now.' : err.message };
        } else {
          updated.push({ role: 'error', text: busy ? 'Gemini is busy right now.' : err.message });
        }
        return updated;
      });
    } finally {
      setLoading(false);
    }
  };

  const retryLastPrompt = async () => {
    if (!lastPrompt || loading) return;
    setBusyNotice(false);
    setLoading(true);
    const updated = [...messages];
    if (updated[updated.length - 1]?.role === 'error') updated.pop();
    if (updated[updated.length - 1]?.role === 'assistant' && !updated[updated.length - 1].text) updated.pop();
    const retryHistory = compactHistory(updated)
      .filter((message, index, list) => !(index === list.length - 1 && message.role === 'user' && message.text === lastPrompt));
    setMessages([...updated, { role: 'assistant', text: '' }]);
    activeRequest.current?.abort();
    activeRequest.current = new AbortController();
    try {
      const appendChunk = streamText((chunk) => {
        setMessages((m) => {
          const updated = [...m];
          const last = updated[updated.length - 1];
          if (last?.role === 'assistant') updated[updated.length - 1] = { ...last, text: last.text + chunk };
          return updated;
        });
      });
      await apiStream('/ai/chat', { message: lastPrompt, mode, history: retryHistory, stream: true }, appendChunk, activeRequest.current.signal);
    } catch (err: any) {
      const busy = err instanceof ApiError && (err.status === 503 || err.status === 429 || err.code === 'UNAVAILABLE');
      setBusyNotice(busy);
      setMessages((m) => {
        const updated = [...m];
        if (updated[updated.length - 1]?.role === 'assistant' && !updated[updated.length - 1].text) {
          updated[updated.length - 1] = { role: 'error', text: busy ? 'Gemini is busy right now.' : err.message };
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
    <div className="jobora-ai-page flex flex-col">
      <div className="jobora-ai-header mb-4">
        <h1 className="text-3xl font-bold flex items-center gap-2"><Sparkles className="w-7 h-7" /> Jobora AI</h1>
        <p className="text-sm">Powered by Gemini via your secure backend. Never fabricates fake AI replies.</p>
        <div className="jobora-ai-modes mt-3">
          {MODES.map((m) => (
            <button key={m.id} onClick={() => setMode(m.id)} className={`jobora-ai-mode ${mode === m.id ? 'is-active' : ''}`}>
              {m.label}
            </button>
          ))}
        </div>
      </div>

      <div className="jobora-ai-chat p-4 space-y-3">
        {messages.length === 0 && (
          <div className="jobora-ai-empty text-sm text-center py-12">
            Ask Jobora AI to prep an interview, draft tailored bullets from your CV, or analyze your tracker.
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`jobora-ai-message p-3 text-sm relative group ${
            m.role === 'user' ? 'jobora-ai-message-user' :
            m.role === 'error' ? 'jobora-ai-message-error' :
            'jobora-ai-message-assistant'
          }`}>
            {m.role === 'assistant' ? <MarkdownRenderer content={m.text} /> : <div>{m.text}</div>}
            {m.role === 'assistant' && (
              <button onClick={() => copyText(m.text, i)} className="jobora-ai-copy absolute top-2 right-2" aria-label="Copy response">
                {copiedIdx === i ? <Check className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4" />}
              </button>
            )}
          </div>
        ))}
        {busyNotice && (
          <div className="jobora-ai-busy flex items-center justify-between gap-3 rounded-lg border px-3 py-2 text-xs">
            <span>Gemini is busy. Please retry shortly.</span>
            <button type="button" onClick={retryLastPrompt} disabled={loading} className="shrink-0 rounded-md border border-amber-700 px-2 py-1 hover:bg-amber-900/60 disabled:opacity-50">
              Retry
            </button>
          </div>
        )}
        {loading && <div className="jobora-ai-thinking text-xs animate-pulse">Jobora AI is thinking...</div>}
      </div>

      <form onSubmit={send} className="jobora-ai-composer">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={`Message Jobora AI (${mode} mode)...`}
          className="jobora-ai-input text-sm"
        />
        <button type="submit" disabled={loading} className="jobora-ai-send">
          <Send className="w-4 h-4" /> <span>Send</span>
        </button>
      </form>
    </div>
  );
}
