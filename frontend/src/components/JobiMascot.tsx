import { useEffect, useState } from 'react';

type Expression = 'happy' | 'thinking' | 'celebrating' | 'sleepy' | 'working';

export function JobiMascot({ expression = 'happy', className = 'w-44 h-44' }: { expression?: Expression; className?: string }) {
  const [eyeOffset, setEyeOffset] = useState({ x: 0, y: 0 });

  useEffect(() => {
    const onMove = (e: MouseEvent) => {
      const x = Math.max(-4, Math.min(4, (e.clientX / window.innerWidth - 0.5) * 10));
      const y = Math.max(-3, Math.min(3, (e.clientY / window.innerHeight - 0.5) * 8));
      setEyeOffset({ x, y });
    };
    window.addEventListener('mousemove', onMove);
    return () => window.removeEventListener('mousemove', onMove);
  }, []);

  return (
    <svg viewBox="0 0 200 200" className={className} role="img" aria-label={`Jobi mascot looking ${expression}`}>
      {/* Mint Hoodie Body */}
      <rect x="45" y="120" width="110" height="65" rx="28" fill="#1d8f70" />
      <rect x="75" y="142" width="50" height="24" rx="8" fill="#157557" />
      {/* Robot Head */}
      <rect x="42" y="34" width="116" height="92" rx="34" fill="#f4f4f5" stroke="#3DFFB0" strokeWidth="4" />
      {/* Face Visor */}
      <rect x="58" y="54" width="84" height="52" rx="18" fill="#1e1b4b" />
      {/* Glowing Purple Eyes */}
      <circle cx={82 + eyeOffset.x} cy={78 + eyeOffset.y} r={expression === 'sleepy' ? 4 : 9} fill="#3DFFB0" />
      <circle cx={118 + eyeOffset.x} cy={78 + eyeOffset.y} r={expression === 'sleepy' ? 4 : 9} fill="#3DFFB0" />
      {/* Smile / Mouth */}
      {expression === 'thinking' ? (
        <line x1="90" y1="95" x2="110" y2="95" stroke="#3DFFB0" strokeWidth="4" strokeLinecap="round" />
      ) : (
        <path d="M88 92 Q100 102 112 92" stroke="#3DFFB0" strokeWidth="4" fill="none" strokeLinecap="round" />
      )}
      {/* Antenna */}
      <line x1="100" y1="34" x2="100" y2="16" stroke="#3DFFB0" strokeWidth="5" strokeLinecap="round" />
      <circle cx="100" cy="14" r="6" fill="#3DFFB0" />
    </svg>
  );
}
