import { useState } from 'react';
import { apiFetch } from '../lib/api';
import { CheckCircle2, BookOpen } from 'lucide-react';

const SUBJECTS = [
  { name: 'SQL & PostgreSQL', lessons: [
    { slug: 'sql-joins', title: 'SQL Joins (INNER, LEFT, RIGHT, FULL)' },
    { slug: 'pg-transactions', title: 'PostgreSQL Transactions & ACID' },
    { slug: 'normalization-3nf', title: 'Database Normalization (1NF, 2NF, 3NF)' },
  ]},
  { name: 'Backend & APIs', lessons: [
    { slug: 'rest-design', title: 'RESTful API Design Principles' },
    { slug: 'jwt-auth', title: 'Authentication with JWT & bcrypt' },
    { slug: 'fastapi-deps', title: 'FastAPI Dependency Injection' },
  ]},
  { name: 'Frontend & React', lessons: [
    { slug: 'react-hooks', title: 'React State, Effects & Custom Hooks' },
    { slug: 'ts-generics', title: 'TypeScript Types & Interfaces' },
    { slug: 'a11y-basics', title: 'Web Accessibility (WCAG) Fundamentals' },
  ]},
  { name: 'Git & DevOps', lessons: [
    { slug: 'git-workflow', title: 'Git Branching, Rebasing & PRs' },
    { slug: 'docker-basics', title: 'Docker Compose for Local Postgres' },
    { slug: 'ci-testing', title: 'Automated Testing with pytest' },
  ]},
];

export function StudyPage() {
  const [completed, setCompleted] = useState<Record<string, boolean>>({});
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const markComplete = async (subject: string, slug: string) => {
    try {
      await apiFetch('/study/progress', {
        method: 'POST',
        body: JSON.stringify({ subject, lesson_slug: slug, completed: true }),
      });
      setCompleted((prev) => ({ ...prev, [slug]: true }));
      setStatusMsg(`Saved progress for "${slug}".`);
    } catch (err: any) {
      setStatusMsg(`Could not save (sign in first): ${err.message}`);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold flex items-center gap-2"><BookOpen className="w-7 h-7 text-purple-400" /> Study Workspace</h1>
      <p className="text-zinc-400 text-sm mt-1">Guided paths synced to your database progress. Opening a lesson never counts as mastery until you complete it.</p>
      {statusMsg && <div className="mt-4 p-3 rounded-lg bg-[#191922] border border-zinc-700 text-xs text-purple-300">{statusMsg}</div>}
      <div className="mt-6 grid md:grid-cols-2 gap-4">
        {SUBJECTS.map((s) => (
          <div key={s.name} className="p-5 rounded-xl bg-[#191922] border border-zinc-800">
            <h2 className="text-lg font-semibold mb-3">{s.name}</h2>
            <div className="space-y-2">
              {s.lessons.map((l) => (
                <div key={l.slug} className="flex items-center justify-between p-3 rounded-lg bg-[#111116] border border-zinc-800 text-sm">
                  <span>{l.title}</span>
                  <button
                    onClick={() => markComplete(s.name, l.slug)}
                    className={`flex items-center gap-1 text-xs px-2.5 py-1 rounded ${completed[l.slug] ? 'bg-green-900/50 text-green-300' : 'bg-purple-600/20 text-purple-300 hover:bg-purple-600 hover:text-white'}`}
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> {completed[l.slug] ? 'Completed' : 'Mark Done'}
                  </button>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
