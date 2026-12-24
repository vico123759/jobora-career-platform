import { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import { Layout } from './components/Layout';
import { JobiMascot } from './components/JobiMascot';
import { AuthPage } from './pages/AuthPage';
import { DashboardPage } from './pages/DashboardPage';
import { DiscoverJobsPage } from './pages/DiscoverJobsPage';
import { ApplicationsPage } from './pages/ApplicationsPage';
import { JoboraAIPage } from './pages/JoboraAIPage';
import { DeepResearchPage } from './pages/DeepResearchPage';
import { CreateImagePage } from './pages/CreateImagePage';
import { StudyPage } from './pages/StudyPage';
import { CalendarPage } from './pages/CalendarPage';
import { CompaniesPage } from './pages/CompaniesPage';
import { DocumentsPage } from './pages/DocumentsPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { SettingsPage } from './pages/SettingsPage';
import { HelpAndLegalPage } from './pages/HelpAndLegalPage';
import { InterviewPrepPage } from './pages/InterviewPrepPage';
import './pages/HomePage.css';

function LandingPage() {
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    if (reduceMotion) return;

    const root = document.querySelector<HTMLElement>('.home-page');
    const onScroll = () => {
      if (!root) return;
      const y = Math.min(window.scrollY, 900);
      root.style.setProperty('--home-scroll-far', `${y * -0.08}px`);
      root.style.setProperty('--home-scroll-near', `${y * -0.14}px`);
    };
    const onPointerMove = (event: PointerEvent) => {
      if (!root) return;
      const rect = root.getBoundingClientRect();
      root.style.setProperty('--home-pointer-x', `${event.clientX - rect.left}px`);
      root.style.setProperty('--home-pointer-y', `${event.clientY - rect.top}px`);
    };

    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    root?.addEventListener('pointermove', onPointerMove);
    return () => {
      window.removeEventListener('scroll', onScroll);
      root?.removeEventListener('pointermove', onPointerMove);
    };
  }, [reduceMotion]);

  const reveal = reduceMotion ? {} : { initial: { opacity: 0, y: 22 }, whileInView: { opacity: 1, y: 0 }, viewport: { once: true, amount: 0.18 }, transition: { duration: 0.55, ease: 'easeOut' as const } };

  return (
    <div className="home-page">
      <div className="home-aura home-aura-far" aria-hidden="true" />
      <div className="home-aura home-aura-near" aria-hidden="true" />
      <header className="home-nav">
        <Link to="/" className="home-logo" aria-label="Jobora home">Jobora</Link>
        <nav className="home-nav-actions" aria-label="Primary navigation">
          <Link to="/auth" className="home-nav-secondary">Log in</Link>
          <Link to="/dashboard" className="home-nav-primary">Launch App</Link>
        </nav>
      </header>

      <main className="home-main">
        <section className="home-hero">
          <motion.div className="home-hero-copy" initial={reduceMotion ? undefined : { opacity: 0, y: 24 }} animate={reduceMotion ? undefined : { opacity: 1, y: 0 }} transition={{ duration: 0.65, ease: 'easeOut' }}>
            <motion.span className="home-eyebrow" initial={reduceMotion ? undefined : { opacity: 0, x: -12 }} animate={reduceMotion ? undefined : { opacity: 1, x: 0 }} transition={{ delay: 0.12, duration: 0.45 }}>By DarkVicoNox</motion.span>
            <h1>
              Your career. <span>Your control.</span>
            </h1>
            <p>
              Your dream job called. You missed it. Track real applications, prep interviews, research companies, and study with Jobora AI.
            </p>
            <div className="home-ctas">
              <Link to="/auth" className="home-cta home-cta-primary">Get Started Free</Link>
              <Link to="/applications" className="home-cta home-cta-secondary">Open Tracker</Link>
            </div>
          </motion.div>

          <motion.div className="home-mascot-stage" initial={reduceMotion ? undefined : { opacity: 0, scale: 0.94, y: 18 }} animate={reduceMotion ? undefined : { opacity: 1, scale: 1, y: 0 }} transition={{ delay: 0.18, duration: 0.7, ease: 'easeOut' }}>
            <div className="home-mascot-halo" aria-hidden="true" />
            <JobiMascot expression="happy" className="home-mascot" />
            <p>Meet Jobi — watching your cursor, cheering your offers.</p>
          </motion.div>
        </section>

        <motion.section className="home-proof" {...reveal}>
          {[
            ['Track real applications', 'Keep every opportunity, status, note, and follow-up in one focused workspace.'],
            ['Prep interviews', 'Practice realistic interview answers and get structured feedback.'],
            ['Research companies', 'Turn role and company questions into a clearer career plan.'],
            ['Study with Jobora AI', 'Keep learning, preparing, and improving inside the same platform.'],
          ].map(([title, description], index) => (
            <motion.article
              className="home-feature"
              key={title}
              {...reveal}
              transition={{ duration: 0.5, delay: reduceMotion ? 0 : index * 0.08, ease: 'easeOut' as const }}
              onPointerMove={(event) => {
                const rect = event.currentTarget.getBoundingClientRect();
                event.currentTarget.style.setProperty('--feature-x', `${event.clientX - rect.left}px`);
                event.currentTarget.style.setProperty('--feature-y', `${event.clientY - rect.top}px`);
              }}
            >
              <span className="home-feature-index">0{index + 1}</span>
              <h2>{title}</h2>
              <p>{description}</p>
            </motion.article>
          ))}
        </motion.section>
      </main>

      <footer className="home-footer">
        Jobora © {new Date().getFullYear()} DarkVicoNox · <Link to="/help">Privacy, Terms, Cookies &amp; Support</Link>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/auth" element={<AuthPage />} />
        <Route path="/reset-password" element={<AuthPage />} />
        <Route path="/dashboard" element={<Layout><DashboardPage /></Layout>} />
        <Route path="/discover" element={<Layout><DiscoverJobsPage /></Layout>} />
        <Route path="/applications" element={<Layout><ApplicationsPage /></Layout>} />
        <Route path="/interviews" element={<Layout><InterviewPrepPage /></Layout>} />
        <Route path="/ai" element={<Layout><JoboraAIPage /></Layout>} />
        <Route path="/research" element={<Layout><DeepResearchPage /></Layout>} />
        <Route path="/images" element={<Layout><CreateImagePage /></Layout>} />
        <Route path="/study" element={<Layout><StudyPage /></Layout>} />
        <Route path="/calendar" element={<Layout><CalendarPage /></Layout>} />
        <Route path="/companies" element={<Layout><CompaniesPage /></Layout>} />
        <Route path="/documents" element={<Layout><DocumentsPage /></Layout>} />
        <Route path="/analytics" element={<Layout><AnalyticsPage /></Layout>} />
        <Route path="/settings" element={<Layout><SettingsPage /></Layout>} />
        <Route path="/help" element={<Layout><HelpAndLegalPage /></Layout>} />
      </Routes>
    </BrowserRouter>
  );
}
