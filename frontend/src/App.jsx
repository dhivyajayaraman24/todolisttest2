import { useCallback, useEffect, useRef, useState } from 'react';

import { fetchCapabilities, fetchTasks } from './api.js';
import SignIn from './SignIn.jsx';
import TaskList from './TaskList.jsx';
import './styles.css';

const SIGN_IN_REASONS = {
  expired: 'That sign-in link expired. Request a fresh link to continue.',
  fresh_link_required:
    'That sign-in link was already used or could not be verified. ' +
    'Request a fresh link to continue.',
  temporary: 'Sign-in verification is temporarily unavailable.',
};

export default function App({ initialReason = '' }) {
  const [tasks, setTasks] = useState([]);
  const [view, setView] = useState('loading');
  const [capabilities, setCapabilities] = useState({ localPreviewLogin: false });
  const [errorMessage, setErrorMessage] = useState('');
  const [theme, setTheme] = useState('light');
  const headingRef = useRef(null);
  const guidance =
    SIGN_IN_REASONS[initialReason] || 'Sign in to manage your private list.';

  const loadTasks = useCallback(async ({ showLoading = false } = {}) => {
    if (showLoading) {
      setView('loading');
    }
    setErrorMessage('');
    try {
      const result = await fetchTasks();
      setTasks(result);
      setView('tasks');
    } catch (error) {
      if (error.status === 401) {
        setTasks([]);
        setView('signin');
      } else {
        setErrorMessage(error.message);
        setView('listError');
      }
    }
  }, []);

  function handleSessionLost() {
    setTasks([]);
    setErrorMessage('');
    setView('signin');
  }

  useEffect(() => {
    let isCurrent = true;

    async function bootstrap() {
      const runtimeCapabilities = await fetchCapabilities();
      if (!isCurrent) {
        return;
      }
      setCapabilities(runtimeCapabilities);
      await loadTasks({ showLoading: true });
    }

    bootstrap().catch((error) => {
      if (isCurrent) {
        setErrorMessage(error.message);
        setView('listError');
      }
    });

    return () => {
      isCurrent = false;
    };
  }, [loadTasks]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    headingRef.current?.focus();
  }, [view]);

  if (view === 'loading') {
    return (
      <AppShell
        currentView="Loading"
        theme={theme}
        onToggleTheme={() => setTheme(nextTheme(theme))}
      >
        <section className="state-panel" aria-labelledby="loading-title">
          <h1 id="loading-title" ref={headingRef} tabIndex="-1">
            Loading your list
          </h1>
          <p className="guidance">Checking your private workspace.</p>
        </section>
      </AppShell>
    );
  }

  if (view === 'signin') {
    return (
      <AppShell
        currentView="Sign in"
        theme={theme}
        onToggleTheme={() => setTheme(nextTheme(theme))}
      >
        <SignIn
          guidance={guidance}
          errorMessage={errorMessage}
          headingRef={headingRef}
          localPreviewLogin={capabilities.localPreviewLogin}
          onSignedIn={() => loadTasks({ showLoading: false })}
        />
      </AppShell>
    );
  }

  if (view === 'listError') {
    return (
      <AppShell
        currentView="List unavailable"
        theme={theme}
        onToggleTheme={() => setTheme(nextTheme(theme))}
      >
        <section className="state-panel" aria-labelledby="list-error-title">
          <p className="eyebrow">Private workspace</p>
          <h1 id="list-error-title" ref={headingRef} tabIndex="-1">
            My to-do list
          </h1>
          <p className="error" role="alert">
            {errorMessage || 'The list could not be loaded.'}
          </p>
          <button type="button" onClick={() => loadTasks({ showLoading: true })}>
            Retry
          </button>
        </section>
      </AppShell>
    );
  }

  return (
    <AppShell
      currentView="My to-do list"
      theme={theme}
      onToggleTheme={() => setTheme(nextTheme(theme))}
    >
      <TaskList
        tasks={tasks}
        headingRef={headingRef}
        onTasksChange={setTasks}
        onReload={loadTasks}
        onSessionLost={handleSessionLost}
      />
    </AppShell>
  );
}

function AppShell({ children, currentView, theme, onToggleTheme }) {
  return (
    <>
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <div className="app-shell">
        <header className="shell-header" aria-label="Application">
          <a className="brand" href="#main-content" aria-label="Private workspace">
            <span className="brand-mark" aria-hidden="true">
              ✓
            </span>
            <span>Private workspace</span>
          </a>
          <div className="shell-tools">
            <span className="view-label" aria-live="polite">
              {currentView}
            </span>
            <button
              type="button"
              className="theme-toggle"
              aria-pressed={theme === 'dark'}
              onClick={onToggleTheme}
            >
              {theme === 'dark' ? 'Light' : 'Dark'}
            </button>
          </div>
        </header>
        <main id="main-content" className="main-content">
          {children}
        </main>
        <footer className="privacy-footer">
          Private task titles stay in this workspace and are never shown on
          sign-in screens.
        </footer>
      </div>
    </>
  );
}

function nextTheme(theme) {
  return theme === 'dark' ? 'light' : 'dark';
}
