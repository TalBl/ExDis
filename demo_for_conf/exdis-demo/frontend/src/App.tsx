import { useEffect, useState } from 'react';
import { useStore } from './store/useStore';
import { api } from './api/client';
import { Breadcrumbs } from './components/Breadcrumbs';
import { WelcomePage } from './pages/WelcomePage';
import { FeaturesPage } from './pages/FeaturesPage';
import { GraphPage } from './pages/GraphPage';
import { ExplanationsPage } from './pages/ExplanationsPage';

function App() {
  const { session, setSession, currentStep, setError, error } = useStore();
  const [initializing, setInitializing] = useState(true);

  // Initialize session on mount
  useEffect(() => {
    const initSession = async () => {
      try {
        const newSession = await api.createSession();
        setSession(newSession);
      } catch (err) {
        setError('Failed to connect to server. Please ensure the backend is running.');
        console.error('Session init error:', err);
      } finally {
        setInitializing(false);
      }
    };

    initSession();
  }, [setSession, setError]);

  // Scroll to top when navigating between pages
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, [currentStep]);

  if (initializing) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Initializing ExDis...</p>
        </div>
      </div>
    );
  }

  if (error && !session) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="card max-w-md text-center">
          <div className="text-red-500 text-5xl mb-4">!</div>
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Connection Error</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="btn btn-primary"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  // Welcome page has its own layout
  if (currentStep === 'welcome') {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-50 to-primary-50">
        <main className="max-w-7xl mx-auto px-4 py-8">
          <WelcomePage />
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-[1920px] mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">ExDis</h1>
              <p className="text-sm text-gray-500">
                Causal Explanations for Disparate Trends
              </p>
            </div>
            <div className="text-sm text-gray-400">
              Session: {session?.session_id.slice(0, 8)}...
            </div>
          </div>
        </div>
      </header>

      {/* Breadcrumb Navigation */}
      <Breadcrumbs />

      {/* Main Content */}
      <main className="max-w-[1920px] mx-auto px-4 py-8">
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
            <button
              onClick={() => setError(null)}
              className="ml-4 text-red-500 hover:text-red-700"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Wizard Pages */}
        {currentStep === 'features' && <FeaturesPage />}
        {currentStep === 'graph' && <GraphPage />}
        {currentStep === 'explanations' && <ExplanationsPage />}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-auto">
        <div className="max-w-[1920px] mx-auto px-4 py-4 text-center text-sm text-gray-500">
          ExDis Platform - Academic Research Use Only
        </div>
      </footer>
    </div>
  );
}

export default App;
