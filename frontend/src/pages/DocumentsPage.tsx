import { useEffect, useState } from 'react';
import { apiFetch } from '../lib/api';
import { Trash2, Download, Upload } from 'lucide-react';

interface DocItem { id: number; filename: string; category: string; file_size: number; created_at: string; }

export function DocumentsPage() {
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const base = import.meta.env.VITE_API_BASE_URL || 'https://jobora-api.onrender.com/api/v1';

  const load = () => apiFetch<DocItem[]>('/documents').then(setDocs).catch((e) => setMsg(e.message));
  useEffect(() => { load(); }, []);

  const onUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const token = localStorage.getItem('jobora_token');
    const fd = new FormData();
    fd.append('file', file);
    fd.append('category', 'cv');
    const res = await fetch(`${base}/documents/upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: fd,
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      setMsg(data.detail || 'Upload failed.');
    } else {
      setMsg(`Uploaded ${file.name}.`);
      load();
    }
  };

  const download = (doc: DocItem) => {
    const token = localStorage.getItem('jobora_token');
    fetch(`${base}/documents/${doc.id}/download`, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
      .then((r) => r.blob())
      .then((b) => {
        const a = document.createElement('a');
        a.href = URL.createObjectURL(b);
        a.download = doc.filename;
        a.click();
      });
  };

  const del = async (id: number) => {
    await apiFetch(`/documents/${id}`, { method: 'DELETE' });
    setDocs((prev) => prev.filter((d) => d.id !== id));
  };

  return (
    <div>
      <div className="flex flex-wrap justify-between items-center gap-3">
        <div>
          <h1 className="text-3xl font-bold">Documents</h1>
          <p className="text-sm text-zinc-400">Private storage for CVs & cover letters (PDF, DOCX, TXT up to 10 MB).</p>
        </div>
        <label className="px-4 py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-sm font-medium cursor-pointer flex items-center gap-2">
          <Upload className="w-4 h-4" /> Upload File
          <input type="file" accept=".pdf,.docx,.txt" onChange={onUpload} className="hidden" />
        </label>
      </div>
      {msg && <div className="mt-4 p-3 rounded-lg bg-[#191922] border border-zinc-700 text-sm text-purple-300">{msg}</div>}
      <div className="mt-5 space-y-2">
        {docs.map((d) => (
          <div key={d.id} className="p-3 rounded-xl bg-[#191922] border border-zinc-800 flex justify-between items-center text-sm">
            <div>
              <div className="font-medium">{d.filename}</div>
              <div className="text-xs text-zinc-400">{(d.file_size / 1024).toFixed(1)} KB · {new Date(d.created_at).toLocaleDateString()}</div>
            </div>
            <div className="flex gap-2">
              <button onClick={() => download(d)} className="text-zinc-400 hover:text-white"><Download className="w-4 h-4" /></button>
              <button onClick={() => del(d.id)} className="text-zinc-500 hover:text-red-400"><Trash2 className="w-4 h-4" /></button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
