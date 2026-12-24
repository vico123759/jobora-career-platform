import { useEffect, useMemo, useState } from 'react';
import { apiFetch, apiStream } from '../lib/api';
import { MarkdownRenderer } from '../components/MarkdownRenderer';
import { Award, BarChart3, BookOpen, CheckCircle2, ChevronRight, LockKeyhole, RotateCcw, Send, Target, X } from 'lucide-react';
import './StudyPage.css';

type Lesson = { slug: string; title: string; content: string };
type QuizQuestion = { id: string; prompt: string; type: 'mcq'; options: string[]; answer: string } | { id: string; prompt: string; type: 'short'; keywords: string[] };
type Track = { name: string; description: string; lessons: Lesson[]; quiz: QuizQuestion[] };

const TRACKS: Track[] = [
  {
    name: 'SQL & PostgreSQL',
    description: 'Relational modeling, querying, transactions, and PostgreSQL fundamentals.',
    lessons: [
      { slug: 'sql-joins', title: 'Joins and relationships', content: '## Joining relational data\n\nJoins combine rows from related tables using a join condition.\n\n- `INNER JOIN` returns matching rows from both tables.\n- `LEFT JOIN` keeps every left row and nullable unmatched right values.\n- `FULL JOIN` includes unmatched rows from both sides.\n\n```sql\nSELECT c.name, o.created_at\nFROM customers c\nLEFT JOIN orders o ON o.customer_id = c.id;\n```\n\nUse a join only when the tables have a clear relationship, and qualify columns to avoid ambiguity.' },
      { slug: 'pg-transactions', title: 'Transactions and ACID', content: '## PostgreSQL transactions\n\nA transaction groups statements into an atomic unit of work.\n\n| Property | Meaning |\n| --- | --- |\n| Atomicity | All changes commit or roll back together |\n| Consistency | Valid constraints remain satisfied |\n| Isolation | Concurrent transactions are controlled |\n| Durability | Committed changes survive failure |\n\n```sql\nBEGIN;\nUPDATE accounts SET balance = balance - 100 WHERE id = 1;\nUPDATE accounts SET balance = balance + 100 WHERE id = 2;\nCOMMIT;\n```\n\nUse transactions for multi-statement operations that must succeed or fail together.' },
    ],
    quiz: [
      { id: 'q1', prompt: 'Which join keeps all rows from the left table?', type: 'mcq', options: ['INNER JOIN', 'LEFT JOIN', 'CROSS JOIN'], answer: 'LEFT JOIN' },
      { id: 'q2', prompt: 'Which isolation property prevents readers and writers from seeing inconsistent intermediate results?', type: 'mcq', options: ['Isolation', 'Durability', 'Atomicity'], answer: 'Isolation' },
      { id: 'q3', prompt: 'Briefly explain why a bank transfer should use a transaction.', type: 'short', keywords: ['atomic', 'rollback', 'together', 'commit'] },
    ],
  },
  {
    name: 'Backend & APIs',
    description: 'REST design, authentication, dependencies, and robust service boundaries.',
    lessons: [
      { slug: 'rest-design', title: 'RESTful API design', content: '## REST API design\n\nREST resources should have stable URLs and use HTTP methods consistently.\n\n- `GET /users` lists users.\n- `POST /users` creates a user.\n- `PATCH /users/{id}` applies a partial update.\n- `DELETE /users/{id}` removes a resource.\n\nUse status codes that describe the outcome: `200`, `201`, `400`, `401`, `403`, `404`, and `500` should not be used interchangeably.\n\n### Error shape\n\n```json\n{ \"detail\": \"User not found\" }\n```\n\nKeep schemas predictable and avoid encoding operations as unrelated resource names.' },
      { slug: 'jwt-auth', title: 'Authentication boundaries', content: '## JWT authentication\n\nAuthentication establishes identity; authorization decides what that identity may do.\n\n1. Verify credentials securely.\n2. Issue a short-lived signed token with an audience and expiry.\n3. Validate signature, expiry, issuer, and audience on protected requests.\n4. Apply resource-level authorization.\n\n### Security checklist\n\n- Never store passwords as plain text; use bcrypt or Argon2.\n- Keep secrets server-side.\n- Prefer secure, appropriately scoped cookies or a documented token strategy.\n- Fail closed when authorization cannot be determined.' },
    ],
    quiz: [
      { id: 'q1', prompt: 'Which method should be used to create a new user resource?', type: 'mcq', options: ['GET', 'POST', 'DELETE'], answer: 'POST' },
      { id: 'q2', prompt: 'What does authorization determine?', type: 'mcq', options: ['Who the caller is', 'What the caller may do', 'Where the server runs'], answer: 'What the caller may do' },
      { id: 'q3', prompt: 'Name one important JWT validation or security concern.', type: 'short', keywords: ['expiry', 'expiration', 'signature', 'audience', 'issuer', 'secret'] },
    ],
  },
  {
    name: 'Frontend & React',
    description: 'TypeScript, component state, effects, and accessible interfaces.',
    lessons: [
      { slug: 'react-hooks', title: 'React state and effects', content: '## State and effects\n\nState represents information that changes a rendered UI. Derive values when possible instead of duplicating state.\n\n```tsx\nconst [query, setQuery] = useState(\"\");\nconst filtered = items.filter((item) => item.includes(query));\n```\n\nUse `useEffect` for synchronization with systems outside React, such as subscriptions or browser APIs. Include every dependency used by the effect and clean up resources.\n\nPrefer focused components and custom hooks when logic is reused across views.' },
      { slug: 'ts-types', title: 'TypeScript types and interfaces', content: '## TypeScript modeling\n\nUse types and interfaces to make component and API boundaries explicit.\n\n```ts\ninterface User {\n  id: number;\n  email: string;\n}\n\ntype UpdateUser = Partial<User>;\n```\n\n- **Type unions** model alternatives.\n- **Generics** preserve relationships between input and output types.\n- **Unknown** is safer than `any` for unvalidated external data.\n\nValidate runtime boundaries even when a TypeScript interface describes the expected shape.' },
    ],
    quiz: [
      { id: 'q1', prompt: 'Which React hook is appropriate for external synchronization?', type: 'mcq', options: ['useEffect', 'useId', 'useState'], answer: 'useEffect' },
      { id: 'q2', prompt: 'Which type is safer for unvalidated external data than any?', type: 'mcq', options: ['unknown', 'never', 'void'], answer: 'unknown' },
      { id: 'q3', prompt: 'Explain briefly why runtime validation can matter in TypeScript applications.', type: 'short', keywords: ['runtime', 'external', 'api', 'network', 'shape', 'validate'] },
    ],
  },
  {
    name: 'DevOps & Security',
    description: 'Git workflows, containers, CI, secure configuration, and operations.',
    lessons: [
      { slug: 'containers-ci', title: 'Containers and CI', content: '## Containers and continuous integration\n\nContainers package application code and dependencies for repeatable execution.\n\n```yaml\nservices:\n  app:\n    build: .\n    ports:\n      - \"3000:3000\"\n```\n\nA CI pipeline should validate code consistently on every change: install dependencies, run focused tests, lint or type-check, build, and publish an artifact only after gates pass.\n\n### Operations\n\n- Use immutable artifacts.\n- Keep environment-specific configuration out of images.\n- Prefer least-privilege service accounts.' },
      { slug: 'secure-config', title: 'Secure configuration', content: '## Secrets and threat reduction\n\nSecurity configuration should follow least privilege and fail closed.\n\n- Inject secrets at runtime instead of committing them.\n- Restrict network paths and access policies.\n- Pin critical dependencies and monitor vulnerabilities.\n- Add authentication, authorization, and audit logs to sensitive operations.\n\n### Example\n\nNever place credentials in a Dockerfile or source repository. Provide them through a secret manager or approved runtime environment.' },
    ],
    quiz: [
      { id: 'q1', prompt: 'Where should production secrets normally be injected?', type: 'mcq', options: ['Source repository', 'Runtime secret/configuration system', 'Dockerfile'], answer: 'Runtime secret/configuration system' },
      { id: 'q2', prompt: 'What should a CI pipeline normally do before publishing?', type: 'mcq', options: ['Run validation gates', 'Disable tests', 'Delete the artifact'], answer: 'Run validation gates' },
      { id: 'q3', prompt: 'State one benefit of least-privilege access.', type: 'short', keywords: ['limit', 'reduce', 'damage', 'scope', 'permissions', 'blast'] },
    ],
  },
];

const LOCAL_KEY = 'jobora-study-workspace';

export function StudyPage() {
  const [completed, setCompleted] = useState<Record<string, boolean>>(() => {
    try { return JSON.parse(localStorage.getItem(LOCAL_KEY) || '{}').completed || {}; } catch { return {}; }
  });
  const [quizScores, setQuizScores] = useState<Record<string, number>>(() => {
    try { return JSON.parse(localStorage.getItem(LOCAL_KEY) || '{}').quizScores || {}; } catch { return {}; }
  });
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [activeLesson, setActiveLesson] = useState<{ track: Track; lesson: Lesson } | null>(null);
  const [quizTrack, setQuizTrack] = useState<Track | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [quizResult, setQuizResult] = useState<{ score: number; passed: boolean } | null>(null);
  const [showPerformance, setShowPerformance] = useState(false);
  const [question, setQuestion] = useState('');
  const [aiAnswer, setAiAnswer] = useState('');
  const [aiLoading, setAiLoading] = useState(false);

  useEffect(() => {
    localStorage.setItem(LOCAL_KEY, JSON.stringify({ completed, quizScores }));
  }, [completed, quizScores]);

  useEffect(() => {
    apiFetch<Array<{ subject: string; lesson_slug: string; completed: boolean; quiz_score?: number }>>('/study/progress')
      .then((rows) => {
        const mergedCompleted = { ...completed };
        const mergedScores = { ...quizScores };
        rows.forEach((row) => {
          if (row.lesson_slug.includes('::stage-assessment')) mergedScores[row.subject] = row.quiz_score || 0;
          else if (row.completed) mergedCompleted[row.lesson_slug] = true;
        });
        setCompleted(mergedCompleted);
        setQuizScores(mergedScores);
      })
      .catch(() => {});
    // Load once; local state is the fallback.
    // eslint-disable-next-line react-hooks/exhaustive-hooks
  }, []);

  const trackUnlocked = (index: number) => index === 0 || (quizScores[TRACKS[index - 1].name] ?? 0) >= 60;
  const trackTopicsComplete = (track: Track) => track.lessons.every((lesson) => completed[lesson.slug]);
  const completedTopics = Object.keys(completed).filter((key) => completed[key]).length;
  const totalTopics = TRACKS.reduce((sum, track) => sum + track.lessons.length, 0);
  const totalProgress = totalTopics ? Math.round((completedTopics / totalTopics) * 100) : 0;

  const strongest = useMemo(() => TRACKS.filter((track) => (quizScores[track.name] ?? 0) >= 80).map((track) => track.name), [quizScores]);
  const reviewTracks = useMemo(() => TRACKS.filter((track) => {
    const score = quizScores[track.name];
    return (score !== undefined && score < 80) || track.lessons.some((lesson) => !completed[lesson.slug]);
  }).map((track) => track.name), [completed, quizScores]);

  const markComplete = async (track: Track, lesson: Lesson) => {
    setCompleted((prev) => ({ ...prev, [lesson.slug]: true }));
    try {
      await apiFetch('/study/progress', { method: 'POST', body: JSON.stringify({ subject: track.name, lesson_slug: lesson.slug, completed: true }) });
      setStatusMsg(`Saved progress for "${lesson.title}".`);
    } catch (err: any) {
      setStatusMsg(`Saved locally. Sync unavailable: ${err.message}`);
    }
  };

  const openQuiz = (track: Track) => {
    setQuizTrack(track);
    setAnswers({});
    setQuizResult(null);
  };

  const submitQuiz = async () => {
    if (!quizTrack) return;
    let correct = 0;
    quizTrack.quiz.forEach((item) => {
      const answer = (answers[item.id] || '').trim();
      if (item.type === 'mcq' && answer === item.answer) correct++;
      if (item.type === 'short' && item.keywords.some((keyword) => answer.toLowerCase().includes(keyword))) correct++;
    });
    const score = Math.round((correct / quizTrack.quiz.length) * 100);
    const passed = score >= 60;
    setQuizResult({ score, passed });
    setQuizScores((prev) => ({ ...prev, [quizTrack.name]: score }));
    try {
      await apiFetch('/study/progress', {
        method: 'POST',
        body: JSON.stringify({ subject: quizTrack.name, lesson_slug: `${quizTrack.name}::stage-assessment`, completed: passed, quiz_score: score }),
      });
    } catch {
      setStatusMsg('Assessment saved locally. Sync unavailable.');
    }
  };

  const askTopic = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!activeLesson || !question.trim()) return;
    setAiLoading(true);
    setAiAnswer('');
    const prompt = `Topic: ${activeLesson.track.name} — ${activeLesson.lesson.title}\nLesson context:\n${activeLesson.lesson.content}\n\nQuestion: ${question.trim()}`;
    try {
      await apiStream('/ai/chat', { message: prompt, mode: 'study', history: [], stream: true }, (text) => setAiAnswer((prev) => prev + text));
    } catch (err: any) {
      setAiAnswer(`AI unavailable: ${err.message}`);
    } finally {
      setAiLoading(false);
    }
  };

  const weakLesson = () => {
    const track = TRACKS.find((item) => reviewTracks.includes(item.name));
    const lesson = track?.lessons.find((item) => !completed[item.slug]) || track?.lessons[0];
    if (track && lesson) setActiveLesson({ track, lesson });
    setShowPerformance(false);
  };

  return (
    <div className="study-workspace">
      <header className="study-header">
        <div>
          <h1><BookOpen /> Tech Study Workspace</h1>
          <p>Technical learning tracks with guided lessons, stage assessments, and mastery gates.</p>
        </div>
        <button type="button" className="study-performance-button" onClick={() => setShowPerformance(true)}><BarChart3 /> Performance</button>
      </header>
      {statusMsg && <div className="study-status" role="status">{statusMsg}</div>}

      <div className="study-overview">
        <div><span>Overall completion</span><strong>{totalProgress}%</strong></div>
        <div className="study-progress"><i style={{ width: `${totalProgress}%` }} /></div>
        <div className="study-streak"><Target /> <span>{completedTopics} topics complete · {Object.keys(quizScores).length} assessments</span></div>
      </div>

      <section className="study-tracks">
        {TRACKS.map((track, index) => {
          const unlocked = trackUnlocked(index);
          const topicsComplete = trackTopicsComplete(track);
          const score = quizScores[track.name];
          return (
            <article key={track.name} className={`study-track ${unlocked ? '' : 'is-locked'}`}>
              <div className="study-track-heading">
                <div><span>Stage {index + 1}</span><h2>{track.name}</h2></div>
                {!unlocked && <LockKeyhole aria-label="Locked" />}
              </div>
              <p>{track.description}</p>
              <div className="study-lessons">
                {track.lessons.map((lesson) => (
                  <button type="button" key={lesson.slug} disabled={!unlocked} onClick={() => setActiveLesson({ track, lesson })} className="study-topic">
                    <span className={completed[lesson.slug] ? 'topic-icon is-complete' : 'topic-icon'}>{completed[lesson.slug] ? <CheckCircle2 /> : <ChevronRight />}</span>
                    <span><strong>{lesson.title}</strong><small>{completed[lesson.slug] ? 'Completed' : 'Open lesson'}</small></span>
                  </button>
                ))}
              </div>
              <div className="study-track-actions">
                {topicsComplete && unlocked ? (
                  <button type="button" onClick={() => openQuiz(track)} className="study-assessment"><Award /> {score === undefined ? 'Take Stage Assessment' : `Retake Assessment · ${score}%`}</button>
                ) : (
                  <span>{unlocked ? 'Complete both topics to unlock assessment' : 'Complete the previous stage assessment'}</span>
                )}
              </div>
            </article>
          );
        })}
      </section>

      {activeLesson && (
        <div className="study-drawer-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setActiveLesson(null); }}>
          <aside className="study-drawer" aria-label={`${activeLesson.lesson.title} study room`}>
            <div className="study-drawer-header">
              <div><small>{activeLesson.track.name}</small><h2>{activeLesson.lesson.title}</h2></div>
              <button type="button" onClick={() => setActiveLesson(null)} aria-label="Close study room"><X /></button>
            </div>
            <div className="study-drawer-scroll">
              <MarkdownRenderer content={activeLesson.lesson.content} />
              <button type="button" className="study-complete" onClick={() => markComplete(activeLesson.track, activeLesson.lesson)}>
                <CheckCircle2 /> {completed[activeLesson.lesson.slug] ? 'Topic completed' : 'Complete topic'}
              </button>
              <section className="study-ai-panel">
                <h3>Ask AI about this topic</h3>
                <p>Questions are scoped to {activeLesson.track.name} — {activeLesson.lesson.title}.</p>
                <form onSubmit={askTopic}>
                  <textarea value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Ask for an explanation or example..." />
                  <button type="submit" disabled={aiLoading || !question.trim()}><Send /> {aiLoading ? 'Thinking...' : 'Ask AI'}</button>
                </form>
                {aiAnswer && <MarkdownRenderer content={aiAnswer} />}
              </section>
            </div>
          </aside>
        </div>
      )}

      {quizTrack && (
        <div className="study-modal-backdrop" role="dialog" aria-modal="true" aria-label={`${quizTrack.name} assessment`}>
          <div className="study-modal">
            <div className="study-modal-header"><div><small>Stage Assessment</small><h2>{quizTrack.name}</h2></div><button type="button" onClick={() => setQuizTrack(null)} aria-label="Close assessment"><X /></button></div>
            {quizTrack.quiz.map((item, index) => (
              <div className="study-question" key={item.id}>
                <strong>{index + 1}. {item.prompt}</strong>
                {item.type === 'mcq' ? item.options.map((option) => (
                  <label key={option}><input type="radio" name={item.id} value={option} checked={answers[item.id] === option} onChange={(event) => setAnswers((prev) => ({ ...prev, [item.id]: event.target.value }))} /> {option}</label>
                )) : (
                  <textarea value={answers[item.id] || ''} onChange={(event) => setAnswers((prev) => ({ ...prev, [item.id]: event.target.value }))} placeholder="Write a short answer..." />
                )}
              </div>
            ))}
            {quizResult && <div className={quizResult.passed ? 'quiz-result passed' : 'quiz-result'}><strong>{quizResult.score}%</strong><span>{quizResult.passed ? 'Stage passed. Next stage unlocked.' : 'Below the 60% mastery gate. Review weak topics or retake.'}</span></div>}
            <div className="study-modal-actions">
              {quizResult ? <button type="button" onClick={() => { setAnswers({}); setQuizResult(null); }}><RotateCcw /> Retake Quiz</button> : <button type="button" onClick={submitQuiz}>Submit Assessment</button>}
            </div>
          </div>
        </div>
      )}

      {showPerformance && (
        <div className="study-modal-backdrop" role="dialog" aria-modal="true" aria-label="Study performance">
          <div className="study-modal performance-modal">
            <div className="study-modal-header"><div><small>Performance</small><h2>Your scorecard</h2></div><button type="button" onClick={() => setShowPerformance(false)} aria-label="Close performance"><X /></button></div>
            <div className="score-grid">
              <div><span>Completion</span><strong>{totalProgress}%</strong></div>
              <div><span>Topics</span><strong>{completedTopics}/{totalTopics}</strong></div>
              <div><span>Assessments</span><strong>{Object.keys(quizScores).length}/{TRACKS.length}</strong></div>
            </div>
            <h3>Topics</h3>
            <div className="performance-topics">
              {TRACKS.flatMap((track) => track.lessons.map((lesson) => (
                <div key={lesson.slug}><span>{lesson.title}</span><strong className={completed[lesson.slug] ? 'complete' : ''}>{completed[lesson.slug] ? 'Completed' : 'Not completed'}</strong></div>
              )))}
            </div>
            <h3>Stage scores</h3>
            <div className="performance-scores">
              {TRACKS.map((track) => <div key={track.name}><span>{track.name}</span><strong>{quizScores[track.name] === undefined ? 'Not taken' : `${quizScores[track.name]}%`}</strong></div>)}
            </div>
            <div className="performance-analysis"><div><h3>Strengths</h3><p>{strongest.length ? strongest.join(', ') : 'Complete assessments to identify strengths.'}</p></div><div><h3>Areas to review</h3><p>{reviewTracks.length ? reviewTracks.join(', ') : 'No current review areas.'}</p></div></div>
            <div className="study-modal-actions">
              <button type="button" onClick={weakLesson}><BookOpen /> Review Weak Topics</button>
              {Object.keys(quizScores).length > 0 && <button type="button" onClick={() => {
                const track = [...TRACKS].reverse().find((item) => quizScores[item.name] !== undefined) || TRACKS[0];
                setShowPerformance(false); openQuiz(track);
              }}><RotateCcw /> Retake Quiz</button>}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
