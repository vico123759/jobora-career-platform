import { useEffect, useState } from 'react';

type AuthMascotProps = {
  activeField: 'email' | 'password' | null;
  mode: 'login' | 'register' | 'verify' | 'forgot' | 'reset';
};

export function AuthMascot({ activeField, mode }: AuthMascotProps) {
  const [blink, setBlink] = useState(false);

  useEffect(() => {
    let blinkTimer: number;
    let closeTimer: number;

    const scheduleBlink = () => {
      blinkTimer = window.setTimeout(() => {
        setBlink(true);
        closeTimer = window.setTimeout(() => setBlink(false), 140);
        scheduleBlink();
      }, 2800 + Math.random() * 2600);
    };

    scheduleBlink();
    return () => {
      window.clearTimeout(blinkTimer);
      window.clearTimeout(closeTimer);
    };
  }, []);

  const speech = mode === 'register'
    ? "HI, I'M JOBORA! Let's land your dream role."
    : "HI, I'M JOBORA! Let's land your dream role. Sign up in 30 seconds to test the platform!";
  const eyesCovered = activeField === 'password';
  const lookingAtEmail = activeField === 'email';

  return (
    <div className="auth-mascot-wrap" aria-label="Jobora mascot">
      <div className="auth-speech-bubble" role="status">{speech}</div>
      <div className={`auth-mascot ${blink ? 'is-blinking' : ''}`}>
        <svg viewBox="0 0 220 170" role="img" aria-label="Jobora robot mascot">
          <g className="auth-mascot-antenna">
            <path d="M110 31 V12" fill="none" stroke="#9AA7A1" strokeWidth="4" strokeLinecap="round" />
            <circle cx="110" cy="9" r="7" fill="#3DFFB0" />
          </g>
          <rect x="48" y="28" width="124" height="94" rx="34" fill="#dfe7e3" stroke="#3DFFB0" strokeWidth="3" />
          <rect x="63" y="48" width="94" height="55" rx="22" fill="#111916" />
          {!eyesCovered && (
            <>
              <circle cx={lookingAtEmail ? 88 : 82} cy={lookingAtEmail ? 74 : 76} r="8" fill="#3DFFB0" />
              <circle cx={lookingAtEmail ? 132 : 138} cy={lookingAtEmail ? 74 : 76} r="8" fill="#3DFFB0" />
            </>
          )}
          {eyesCovered && (
            <>
              <path d="M71 76 Q87 62 103 76" fill="none" stroke="#3DFFB0" strokeWidth="8" strokeLinecap="round" />
              <path d="M117 76 Q133 62 149 76" fill="none" stroke="#3DFFB0" strokeWidth="8" strokeLinecap="round" />
            </>
          )}
          <path d="M92 91 Q110 104 128 91" fill="none" stroke="#9AA7A1" strokeWidth="4" strokeLinecap="round" />
          <rect x="67" y="118" width="86" height="42" rx="18" fill="#dfe7e3" stroke="#3DFFB0" strokeWidth="3" />
        </svg>
      </div>
    </div>
  );
}
