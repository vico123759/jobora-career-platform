import { useEffect, useMemo, useState } from 'react';
import { apiFetch, apiStream } from '../lib/api';
import { MarkdownRenderer } from '../components/MarkdownRenderer';
import { SOFTWARE_ENGINEERING_COURSE, TRACKS } from '../data/softwareEngineeringCurriculum';
import type { CurriculumTrack, CurriculumLesson } from '../data/softwareEngineeringCurriculum';
import { Award, BarChart3, BookOpen, CheckCircle2, ChevronRight, Clipboard, LockKeyhole, Printer, RotateCcw, Send, Target, X } from 'lucide-react';
import './StudyPage.css';

const LOCAL_KEY = 'jobora-study-workspace';

export function StudyPage() {
  const [completed, setCompleted] = useState<Record<string, boolean>>(() => {
    try { return JSON.parse(localStorage.getItem(LOCAL_KEY) || '{}').completed || {}; } catch { return {}; }
  });
  const [quizScores, setQuizScores] = useState<Record<string, number>>(() => {
    try { return JSON.parse(localStorage.getItem(LOCAL_KEY) || '{}').quizScores || {}; } catch { return {}; }
  });
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [activeLesson, setActiveLesson] = useState<{ track: CurriculumTrack; lesson: CurriculumLesson } | null>(null);
  const [quizTrack, setQuizTrack] = useState<CurriculumTrack | null>(null);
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
    // Load once; API progress is merged with the safe local fallback.
    // eslint-disable-next-line react-hooks/exhaustive-hooks
  }, []);

  const trackUnlocked = (index: number) => index === 0 || (quizScores[TRACKS[index - 1].name] ?? 0) >= 60;
  const trackTopicsComplete = (track: CurriculumTrack) => track.lessons.every((lesson) => completed[lesson.slug]);
  const completedTopics = Object.values(completed).filter(Boolean).length;
  const totalTopics = TRACKS.reduce((sum, track) => sum + track.lessons.length, 0);
  const totalProgress = totalTopics ? Math.round((completedTopics / totalTopics) * 100) : 0;
  const strongest = useMemo(() => TRACKS.filter((track) => (quizScores[track.name] ?? 0) >= 80).map((track) => track.name), [quizScores]);
  const reviewTracks = useMemo(() => TRACKS.filter((track) => {
    const score = quizScores[track.name];
    return (score !== undefined && score < 80) || track.lessons.some((lesson) => !completed[lesson.slug]);
  }).map((track) => track.name), [completed, quizScores]);

  const markComplete = async (track: CurriculumTrack, lesson: CurriculumLesson) => {
    setCompleted((prev) => ({ ...prev, [lesson.slug]: true }));
    try {
      await apiFetch('/study/progress', { method: 'POST', body: JSON.stringify({ subject: track.name, lesson_slug: lesson.slug, completed: true }) });
      setStatusMsg(`Saved progress for "${lesson.title}".`);
    } catch (err: any) {
      setStatusMsg(`Saved locally. Sync unavailable: ${err.message}`);
    }
  };

  const openQuiz = (track: CurriculumTrack) => {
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
    const prompt = `Course: ${SOFTWARE_ENGINEERING_COURSE}\nStage: ${activeLesson.track.name}\nTopic: ${activeLesson.lesson.title}\nLesson summary: ${activeLesson.lesson.summary}\nLesson context:\n${activeLesson.lesson.content}\n\nQuestion: ${question.trim()}`;
    try {
      await apiStream('/ai/chat', { message: prompt, mode: 'study', history: [], stream: true }, (text) => setAiAnswer((prev) => prev + text));
    } catch (err: any) {
      setAiAnswer(`AI unavailable: ${err.message}`);
    } finally {
      setAiLoading(false);
    }
  };

  const copyNotes = async () => {
    if (!activeLesson) return;
    try {
      await navigator.clipboard.writeText(activeLesson.lesson.content);
      setStatusMsg('Lesson notes copied.');
    } catch {
      setStatusMsg('Clipboard unavailable. Use Printable Study View.');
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
          <h1><BookOpen /> Software Engineering Study Workspace</h1>
          <p>{SOFTWARE_ENGINEERING_COURSE}: beginner foundations through production systems.</p>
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
                <div><span>Stage {index === 0 ? '0' : index}</span><h2>{track.name}</h2></div>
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
                  <span>{unlocked ? 'Complete every topic to unlock assessment' : 'Complete the previous stage assessment'}</span>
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
            <div className="study-drawer-toolbar">
              <button type="button" onClick={copyNotes}><Clipboard /> Copy Notes</button>
              <button type="button" onClick={() => window.print()}><Printer /> Printable Study View</button>
            </div>
            <div className="study-drawer-scroll">
              <MarkdownRenderer content={activeLesson.lesson.content} />
              <button type="button" className="study-complete" onClick={() => markComplete(activeLesson.track, activeLesson.lesson)}>
                <CheckCircle2 /> {completed[activeLesson.lesson.slug] ? 'Topic completed' : 'Complete topic'}
              </button>
              <section className="study-ai-panel">
                <h3>Ask AI about this topic</h3>
                <p>Scoped to {SOFTWARE_ENGINEERING_COURSE} · {activeLesson.track.name} · {activeLesson.lesson.title}.</p>
                <form onSubmit={askTopic}>
                  <textarea value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Ask for an explanation or exam example..." />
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
            {quizTrack.quiz.map((item, index) => {
              const answer = (answers[item.id] || '').trim();
              const correct = item.type === 'mcq' ? answer === item.answer : item.keywords.some((keyword) => answer.toLowerCase().includes(keyword));
              return (
                <div className="study-question" key={item.id}>
                  <strong>{index + 1}. {item.prompt}</strong>
                  {item.type === 'mcq' ? item.options.map((option) => (
                    <label key={option}><input type="radio" name={item.id} value={option} checked={answers[item.id] === option} onChange={(event) => setAnswers((prev) => ({ ...prev, [item.id]: event.target.value }))} /> {option}</label>
                  )) : (
                    <textarea value={answers[item.id] || ''} onChange={(event) => setAnswers((prev) => ({ ...prev, [item.id]: event.target.value }))} placeholder="Write a short or scenario answer..." />
                  )}
                  {quizResult && !correct && <div className="quiz-explanation"><strong>Why it was not correct:</strong> {item.explanation}</div>}
                </div>
              );
            })}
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
                <button type="button" key={lesson.slug} onClick={() => { setActiveLesson({ track, lesson }); setShowPerformance(false); }}><span>{lesson.title}</span><strong className={completed[lesson.slug] ? 'complete' : ''}>{completed[lesson.slug] ? 'Completed' : 'Not completed'}</strong></button>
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
