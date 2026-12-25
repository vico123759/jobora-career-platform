import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../lib/api';

export function SettingsPage() {
  const [msg, setMsg] = useState<string | null>(null);
  const [marketing, setMarketing] = useState(false);
  const [deleteConfirmationOpen, setDeleteConfirmationOpen] = useState(false);
  const [deleteConfirmationText, setDeleteConfirmationText] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    apiFetch<{ marketing_consent: boolean }>('/auth/me')
      .then((u) => setMarketing(u.marketing_consent))
      .catch(() => {});
  }, []);

  const toggleMarketing = async () => {
    const next = !marketing;
    try {
      await apiFetch('/auth/preferences', { method: 'PATCH', body: JSON.stringify({ marketing_consent: next }) });
      setMarketing(next);
      setMsg(next ? 'Subscribed to optional product updates.' : 'Unsubscribed from optional marketing emails.');
    } catch (e: any) {
      setMsg(e.message);
    }
  };

  const exportData = async () => {
    try {
      const data = await apiFetch('/auth/export');
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'jobora_my_data_export.json';
      a.click();
    } catch (e: any) {
      setMsg(e.message);
    }
  };

  const logout = () => {
    localStorage.removeItem('jobora_token');
    localStorage.removeItem('jobora_user');
    navigate('/auth');
  };

  const deleteAccount = async () => {
    if (deleteConfirmationText !== 'DELETE') return;
    try {
      await apiFetch('/auth/account', { method: 'DELETE' });
      logout();
    } catch (e: any) {
      setMsg(e.message);
    }
  };

  const closeDeleteConfirmation = () => {
    setDeleteConfirmationOpen(false);
    setDeleteConfirmationText('');
  };

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-3xl font-bold">Settings</h1>
      {msg && <div className="p-3 rounded-lg bg-[#191922] border border-zinc-700 text-sm text-purple-300">{msg}</div>}
      <div className="p-5 rounded-xl bg-[#191922] border border-zinc-800 space-y-3">
        <h2 className="font-semibold">Email Preferences & Unsubscribe</h2>
        <label className="flex items-center gap-3 text-sm cursor-pointer">
          <input type="checkbox" checked={marketing} onChange={toggleMarketing} />
          <span>Receive optional Jobora product updates and career tips</span>
        </label>
      </div>
      <div className="p-5 rounded-xl bg-[#191922] border border-zinc-800 space-y-3">
        <h2 className="font-semibold">Data Portability (GDPR / NDPA)</h2>
        <button onClick={exportData} className="px-4 py-2 rounded-lg border border-zinc-700 text-sm hover:bg-zinc-800">Download All My Data (JSON)</button>
      </div>
      <div className="p-5 rounded-xl bg-[#191922] border border-zinc-800 space-y-3">
        <h2 className="font-semibold">Session</h2>
        <button onClick={logout} className="px-4 py-2 rounded-lg border border-zinc-700 text-sm hover:bg-zinc-800">Log Out</button>
      </div>
      <div className="p-5 rounded-xl bg-red-950/30 border border-red-900 space-y-3">
        <h2 className="font-semibold text-red-300">Danger Zone — Delete Account</h2>
        <p className="text-xs text-zinc-400">Permanently delete your account and all your data.</p>
        {!deleteConfirmationOpen ? (
          <button
            type="button"
            onClick={() => setDeleteConfirmationOpen(true)}
            className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-500 text-sm font-medium text-white"
          >
            Delete My Account
          </button>
        ) : (
          <div className="space-y-3 pt-2">
            <p className="text-sm text-zinc-200">To confirm, type <strong>DELETE</strong> exactly.</p>
            <input
              value={deleteConfirmationText}
              onChange={(event) => setDeleteConfirmationText(event.target.value)}
              className="w-full max-w-xs px-3 py-2 rounded-lg bg-[#111116] border border-zinc-700 text-sm"
              aria-label="Type DELETE to confirm account deletion"
            />
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={deleteAccount}
                disabled={deleteConfirmationText !== 'DELETE'}
                className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-50 text-sm font-medium text-white"
              >
                Permanently Delete Account
              </button>
              <button type="button" onClick={closeDeleteConfirmation} className="px-4 py-2 rounded-lg border border-zinc-700 text-sm hover:bg-zinc-800">Cancel</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
