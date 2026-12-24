import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../lib/api';
import { Eye, EyeOff } from 'lucide-react';

export function AuthPage() {
  const [mode, setMode] = useState<'login' | 'register' | 'verify' | 'forgot' | 'reset'>('login');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [info, setInfo] = useState<string | null>(null);
  const [marketingConsent, setMarketingConsent] = useState(false);
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get('token');
    if (token) {
      setCode(token);
      setMode('reset');
    }
  }, []);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      setInfo(null);
      if (mode === 'register') {
        await apiFetch('/auth/register', {
          method: 'POST',
          body: JSON.stringify({
            email,
            full_name: fullName,
            password,
            marketing_consent: marketingConsent,
          }),
        });
        setMode('verify');
        setInfo('Check your email for the 6-digit verification code.');
        return;
      }

      if (mode === 'verify') {
        await apiFetch('/auth/verify-email', {
          method: 'POST',
          body: JSON.stringify({ email, code }),
        });
        setMode('login');
        setCode('');
        setInfo('Email verified! You can now log in.');
        return;
      }

      if (mode === 'forgot') {
        await apiFetch('/auth/forgot-password', {
          method: 'POST',
          body: JSON.stringify({ email }),
        });
        setMode('reset');
        setCode('');
        setPassword('');
        setInfo('If that email exists, a reset token has been sent. Paste it below with your new password.');
        return;
      }

      if (mode === 'reset') {
        await apiFetch('/auth/reset-password', {
          method: 'POST',
          body: JSON.stringify({ token: code, new_password: password }),
        });
        setMode('login');
        setCode('');
        setPassword('');
        setInfo('Password updated! You can now sign in.');
        return;
      }

      const data = await apiFetch<{ access_token: string; user: any }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      localStorage.setItem('jobora_token', data.access_token);
      localStorage.setItem('jobora_user', JSON.stringify(data.user));
      navigate('/dashboard');
     } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#111116] text-zinc-100 flex items-center justify-center p-6">
      <div className="w-full max-w-md bg-[#191922] border border-zinc-800 rounded-2xl p-6">
        <h2 className="text-2xl font-bold mb-1">{mode === 'login' ? 'Sign in to Jobora' : 'Create your Jobora account'}</h2>
        <p className="text-sm text-zinc-400 mb-5">Your career. Your control.</p>

       {error && <div className="mb-4 p-3 rounded-lg bg-red-950/60 border border-red-800 text-red-200 text-sm">{error}</div>}
       {info && (
          <div className="mb-4 p-3 rounded-lg bg-emerald-950/60 border border-emerald-800 text-emerald-300 text-sm">
            {info}
          </div>
        )}
        
 
        <form onSubmit={submit} className="space-y-4">
          {mode === 'register' && (
            <input
              type="text"
              placeholder="Full name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3 py-2.5 rounded-lg bg-[#111116] border border-zinc-700 text-sm"
              required
            />
          )}
          {mode === 'verify' && (
            <input
              type="text"
              inputMode="numeric"
              maxLength={6}
              placeholder="6-digit verification code"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              required
              className="w-full px-3 py-2.5 rounded-lg bg-[#111116] border border-zinc-800 text-zinc-100 placeholder-zinc-500 text-sm focus:outline-none focus:border-zinc-500"
            />
          )}

          {mode === 'login' && (
  <div className="text-right">
    <button
      type="button"
      onClick={() => { setMode('forgot'); setError(null); setInfo(null); }}
      className="text-xs text-zinc-400 hover:text-white underline"
    >
      Forgot password?
    </button>
  </div>
)}
{mode === 'reset' && (
  <input
    type="text"
    required
    placeholder="Paste reset token"
    value={code}
    onChange={(e) => setCode(e.target.value)}
    className="w-full px-3 py-2.5 rounded-lg bg-[#111116] border border-zinc-800 text-sm text-white"
  />
)}
          <input
            type="email"
            placeholder="Email address"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-3 py-2.5 rounded-lg bg-[#111116] border border-zinc-700 text-sm"
            required
          />
          {mode !== 'verify' && mode !== 'forgot' && (
          <div className="relative">
            <input
              type={showPw ? 'text' : 'password'}
              placeholder="Password (min 8 characters)"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2.5 rounded-lg bg-[#111116] border border-zinc-700 pr-10 text-sm"
              minLength={8}
              required
            />
            <button type="button" onClick={() => setShowPw(!showPw)} className="absolute right-3 top-2.5 text-zinc-400" aria-label="Toggle password visibility">
              {showPw ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
            </button>
          </div>
          )}
         
          {mode === 'register' && (
            <label className="flex items-start gap-2 text-xs text-zinc-400">
              <input type="checkbox" checked={marketingConsent} onChange={(e) => setMarketingConsent(e.target.checked)} className="mt-0.5" />
              <span>Optional: Send me product updates and career tips (unchecked by default).</span>
            </label>
          )}

          <button type="submit" disabled={loading} className="w-full py-2.5 rounded-lg bg-purple-600 hover:bg-purple-500 font-medium text-sm disabled:opacity-50">
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'verify' ? 'Verify email' : mode === 'forgot' ? 'Send reset token' : 'Reset password'}
          </button>
        </form>

        <div className="mt-4 text-center text-xs text-zinc-400">
          {mode === 'login' ? (
            <>New to Jobora? <button onClick={() => setMode('register')} className="text-purple-400 hover:underline">Create an account</button></>
          ) : (
            <>Already have an account? <button onClick={() => setMode('login')} className="text-purple-400 hover:underline">Sign in</button></>
          )}
        </div>
      </div>
    </div>
  );
}
