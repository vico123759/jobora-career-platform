import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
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

function LandingPage() {
  return (
    <div className="min-h-screen bg-[#111116] text-zinc-100 flex flex-col">
      <header className="max-w-6xl w-full mx-auto px-6 py-5 flex items-center justify-between">
        <span className="text-2xl font-bold text-purple-400">Jobora</span>
        <div className="flex gap-3">
          <Link to="/auth" className="px-4 py-2 rounded-lg border border-zinc-700 hover:bg-zinc-800 text-sm">Log in</Link>
          <Link to="/dashboard" className="px-4 py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-sm font-medium">Launch App</Link>
        </div>
      </header>
      <main className="flex-1 max-w-6xl w-full mx-auto px-6 py-16 grid md:grid-cols-2 gap-12 items-center">
        <div>
          <span className="text-xs uppercase tracking-widest text-purple-400">By DarkVicoNox</span>
          <h1 className="text-4xl md:text-6xl font-extrabold mt-3 leading-tight">
            Your career. <span className="text-purple-400">Your control.</span>
          </h1>
          <p className="text-zinc-400 mt-5 text-lg">
            Your dream job called. You missed it. Track real applications, prep interviews, research companies, and study with Jobora AI.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/auth" className="px-6 py-3 rounded-xl bg-purple-600 hover:bg-purple-500 font-medium">Get Started Free</Link>
            <Link to="/applications" className="px-6 py-3 rounded-xl border border-zinc-700 hover:bg-zinc-800 font-medium">Open Tracker</Link>
          </div>
        </div>
        <div className="flex flex-col items-center justify-center">
          <JobiMascot expression="happy" className="w-64 h-64" />
          <p className="text-sm text-zinc-400 mt-2">Meet Jobi — watching your cursor, cheering your offers.</p>
        </div>
      </main>
      <footer className="border-t border-zinc-800 py-6 text-center text-xs text-zinc-500">
        Jobora © {new Date().getFullYear()} DarkVicoNox · <Link to="/help" className="hover:text-purple-400">Privacy, Terms, Cookies & Support</Link>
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
