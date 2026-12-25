import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { API_BASE, apiFetch } from '../lib/api';
import { Check, Eye, EyeOff, LoaderCircle } from 'lucide-react';
import { AuthMascot } from '../components/AuthMascot';
import './AuthPage.css';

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
  const [submitSuccess, setSubmitSuccess] = useState(false);
  const [confetti, setConfetti] = useState(false);
  const [toast, setToast] = useState<{ kind: 'error' | 'success'; text: string } | null>(null);
  const [activeField, setActiveField] = useState<'email' | 'password' | null>(null);
  const navigate = useNavigate();

useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get('token');
    if (token) {
      setCode(token);
      setMode('reset');
    }

    const fragmentParams = new URLSearchParams(window.location.hash.replace(/^#/, ''));
    const oauthStatus = fragmentParams.get('oauth');
    if (oauthStatus === 'error') {
      setError(fragmentParams.get('message') || 'Google sign-in failed. Please try again.');
      window.history.replaceState({}, '', window.location.pathname + window.location.search);
      return;
    }
    if (oauthStatus === 'success') {
      const oauthToken = fragmentParams.get('access_token');
      if (!oauthToken) {
        setError('Google sign-in completed without a session token.');
        window.history.replaceState({}, '', window.location.pathname + window.location.search);
        return;
      }
      localStorage.setItem('jobora_token', oauthToken);
      window.history.replaceState({}, '', window.location.pathname + window.location.search);
      apiFetch<{ id: number; email: string; full_name: string }>('/auth/me')
        .then((user) => {
          localStorage.setItem('jobora_user', JSON.stringify(user));
          navigate('/dashboard');
        })
        .catch((err: any) => {
          localStorage.removeItem('jobora_token');
          setError(err.message || 'Google sign-in could not establish a session.');
        });
    }
  }, []);

  useEffect(() => {
    if (error) setToast({ kind: 'error', text: error });
  }, [error]);

  useEffect(() => {
    if (info) setToast({ kind: 'success', text: info });
  }, [info]);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const markSuccess = (celebrate = false) => {
    setSubmitSuccess(true);
    if (celebrate) {
      setConfetti(true);
      window.setTimeout(() => setConfetti(false), 1400);
    }
    window.setTimeout(() => setSubmitSuccess(false), 900);
  };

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
        markSuccess(true);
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
        markSuccess();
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
        markSuccess();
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
        markSuccess();
        return;
      }

      const data = await apiFetch<{ access_token: string; user: any }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      localStorage.setItem('jobora_token', data.access_token);
      localStorage.setItem('jobora_user', JSON.stringify(data.user));
      markSuccess();
      navigate('/dashboard');
     } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="auth-page-shell">
      {toast && <div className={`auth-toast is-${toast.kind}`} role="status">{toast.text}</div>}
      {confetti && (
        <div className="auth-confetti" aria-hidden="true">
          {Array.from({ length: 18 }, (_, index) => <i key={index} style={{ '--confetti-index': index } as React.CSSProperties} />)}
        </div>
      )}
      <div className={`auth-stage auth-stage-${mode}`}>
        <div className="auth-lamp" aria-hidden="true">
          <span className="auth-lamp-cord" />
          <span className="auth-lamp-shade" />
          <span className="auth-lamp-glow" />
        </div>
        <AuthMascot activeField={activeField} mode={mode} />
        <section className={`auth-card ${error ? 'has-error' : ''}`} aria-labelledby="auth-heading">
          <header className="auth-card-header">
            <div className="auth-brand-mark" aria-hidden="true">J</div>
            <div key={`heading-${mode}`} className="auth-heading-wrap">
              <h1 id="auth-heading" className="auth-heading">{mode === 'login' ? 'Sign in to Jobora' : mode === 'register' ? 'Create your Jobora account' : mode === 'verify' ? 'Verify your email' : mode === 'forgot' ? 'Reset your password' : 'Choose a new password'}</h1>
              <p className="auth-subheading">Your career. Your control.</p>
            </div>
          </header>

          {(mode === 'login' || mode === 'register') && (
            <div className="auth-mode-toggle" role="tablist" aria-label="Authentication mode">
              <span className={`auth-mode-highlight ${mode === 'register' ? 'is-register' : ''}`} aria-hidden="true" />
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'login'}
                className={mode === 'login' ? 'is-active' : ''}
                onClick={() => setMode('login')}
              >
                Log in
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'register'}
                className={mode === 'register' ? 'is-active' : ''}
                onClick={() => setMode('register')}
              >
                Sign up
              </button>
            </div>
          )}

       {(mode === 'login' || mode === 'register') && (
          <button
            type="button"
            onClick={() => { window.location.href = `${API_BASE}/auth/google/login`; }}
            className="w-full mb-4 px-4 py-2.5 rounded-lg border border-zinc-600 bg-white text-zinc-900 text-sm font-semibold hover:bg-zinc-100"
          >
            Continue with Google
          </button>
       )}
       {error && <div className="mb-4 p-3 rounded-lg bg-red-950/60 border border-red-800 text-red-200 text-sm">{error}</div>}
       {info && (
          <div className="mb-4 p-3 rounded-lg bg-emerald-950/60 border border-emerald-800 text-emerald-300 text-sm">
            {info}
          </div>
        )}
        
 
        <form key={`form-${mode}`} onSubmit={submit} className="auth-form space-y-4">
          {mode === 'register' && (
            <label className="auth-field">
              <input
                type="text"
                placeholder=" "
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
              <span>Full name</span>
              {fullName.trim().length >= 2 && <Check className="auth-valid-check" aria-label="Valid" />}
            </label>
          )}
          {mode === 'verify' && (
            <label className="auth-field">
              <input
                type="text"
                inputMode="numeric"
                maxLength={6}
                placeholder=" "
                value={code}
                onChange={(e) => setCode(e.target.value)}
                required
              />
              <span>6-digit verification code</span>
              {/^\d{6}$/.test(code) && <Check className="auth-valid-check" aria-label="Valid" />}
            </label>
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
  <label className="auth-field">
    <input
      type="text"
      required
      placeholder=" "
      value={code}
      onChange={(e) => setCode(e.target.value)}
    />
    <span>Paste reset token</span>
    {code.trim().length > 0 && <Check className="auth-valid-check" aria-label="Valid" />}
  </label>
)}
          <label className="auth-field">
            <input
              type="email"
              placeholder=" "
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onFocus={() => setActiveField('email')}
              onBlur={() => setActiveField(null)}
              required
            />
            <span>Email address</span>
            {/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) && <Check className="auth-valid-check" aria-label="Valid" />}
          </label>
          {mode !== 'verify' && mode !== 'forgot' && (
          <label className="auth-field auth-password-field">
            <input
              type={showPw ? 'text' : 'password'}
              placeholder=" "
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onFocus={() => setActiveField('password')}
              onBlur={() => setActiveField(null)}
              minLength={8}
              required
            />
            <span>Password (min 8 characters)</span>
            {password.length >= 8 && <Check className="auth-valid-check auth-password-check" aria-label="Valid" />}
            <button type="button" onClick={() => setShowPw(!showPw)} className="auth-password-toggle" aria-label="Toggle password visibility">
              {showPw ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
            </button>
          </label>
          )}
         
          {mode === 'register' && (
            <label className="flex items-start gap-2 text-xs text-zinc-400">
              <input type="checkbox" checked={marketingConsent} onChange={(e) => setMarketingConsent(e.target.checked)} className="mt-0.5" />
              <span>Optional: Send me product updates and career tips (unchecked by default).</span>
            </label>
          )}

          <button type="submit" disabled={loading} className={`auth-submit ${submitSuccess ? 'is-success' : ''}`}>
            {loading ? <><LoaderCircle className="auth-spinner" /> Please wait...</> : submitSuccess ? <><Check /> Success</> : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'verify' ? 'Verify email' : mode === 'forgot' ? 'Send reset token' : 'Reset password'}
          </button>
        </form>

        <div className="auth-mode-switch">
          {mode === 'login' ? (
            <>New to Jobora? <button onClick={() => setMode('register')} className="auth-mode-link">Create an account</button></>
          ) : (
            <>Already have an account? <button onClick={() => setMode('login')} className="auth-mode-link">Sign in</button></>
          )}
        </div>
        </section>
      </div>
    </main>
  );
}
