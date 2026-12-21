import { useEffect, useState } from 'react';

import { fetchTasks } from './api.js';
import SignIn from './SignIn.jsx';
import TaskList from './TaskList.jsx';
import './styles.css';

const SIGN_IN_REASONS = {
  expired: 'That sign-in link expired. Request a fresh link to continue.',
  fresh_link_required: 'Request a fresh link to sign in.',
  temporary: 'Sign-in verification is temporarily unavailable.',
};

export default function App({ initialReason = '' }) {
  const [tasks, setTasks] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSignedIn, setIsSignedIn] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const guidance =
    SIGN_IN_REASONS[initialReason] || 'Sign in to manage your private list.';

  async function loadTasks({ showLoading = true } = {}) {
    if (showLoading) {
      setIsLoading(true);
    }
    setErrorMessage('');
    try {
      const result = await fetchTasks();
      setTasks(result);
      setIsSignedIn(true);
    } catch (error) {
      if (error.status === 401) {
        setIsSignedIn(false);
      } else {
        setErrorMessage(error.message);
      }
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    let isCurrent = true;

    fetchTasks()
      .then((result) => {
        if (isCurrent) {
          setTasks(result);
          setIsSignedIn(true);
        }
      })
      .catch((error) => {
        if (!isCurrent) {
          return;
        }
        if (error.status === 401) {
          setIsSignedIn(false);
        } else {
          setErrorMessage(error.message);
        }
      })
      .finally(() => {
        if (isCurrent) {
          setIsLoading(false);
        }
      });

    return () => {
      isCurrent = false;
    };
  }, []);

  if (isLoading) {
    return (
      <main className="app-shell">
        <section className="signin-panel" aria-label="Loading">
          <p className="guidance">Loading your list.</p>
        </section>
      </main>
    );
  }

  if (!isSignedIn) {
    return (
      <SignIn
        guidance={guidance}
        errorMessage={errorMessage}
        onSignedIn={() => loadTasks({ showLoading: false })}
      />
    );
  }

  return (
    <main className="app-shell task-shell">
      <TaskList
        tasks={tasks}
        onTasksChange={setTasks}
        onReload={loadTasks}
        errorMessage={errorMessage}
      />
    </main>
  );
}
