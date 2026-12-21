import { useState } from 'react';

import { requestSignInLink } from './api.js';
import './styles.css';

const SIGN_IN_REASONS = {
  expired: 'That sign-in link expired. Request a fresh link to continue.',
  fresh_link_required: 'Request a fresh link to sign in.',
  temporary: 'Sign-in verification is temporarily unavailable.',
};

export default function App({ initialReason = '' }) {
  const [email, setEmail] = useState('');
  const [statusMessage, setStatusMessage] = useState('');
  const [errorMessage, setErrorMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const guidance =
    SIGN_IN_REASONS[initialReason] || 'Sign in with your invitation link.';

  async function handleSubmit(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setErrorMessage('');
    setStatusMessage('');

    try {
      const result = await requestSignInLink(email);
      setStatusMessage(result.message);
    } catch (error) {
      setErrorMessage(error.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="app-shell">
      <section className="signin-panel" aria-labelledby="signin-title">
        <p className="eyebrow">Private to-do list</p>
        <h1 id="signin-title">Sign in</h1>
        <p className="guidance">{guidance}</p>
        <form onSubmit={handleSubmit}>
          <label htmlFor="email">Email address</label>
          <div className="form-row">
            <input
              id="email"
              name="email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? 'Sending' : 'Send link'}
            </button>
          </div>
        </form>
        {statusMessage ? <p className="notice">{statusMessage}</p> : null}
        {errorMessage ? <p className="error">{errorMessage}</p> : null}
      </section>
    </main>
  );
}
