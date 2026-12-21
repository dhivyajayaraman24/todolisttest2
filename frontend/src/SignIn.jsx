import { useState } from 'react';

import { previewLogin, requestSignInLink } from './api.js';

const IS_LOCAL_PREVIEW = import.meta.env.VITE_LOCAL_PREVIEW === 'true';

export default function SignIn({ guidance, errorMessage, onSignedIn }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [statusMessage, setStatusMessage] = useState('');
  const [formError, setFormError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handlePasswordSubmit(event) {
    event.preventDefault();
    setIsSubmitting(true);
    setFormError('');
    setStatusMessage('');

    try {
      if (!IS_LOCAL_PREVIEW) {
        throw new Error('Use the sign-in link flow for this environment.');
      }
      await previewLogin(email, password);
      await onSignedIn();
    } catch (error) {
      setFormError(error.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleLinkRequest(event) {
    event?.preventDefault();
    setIsSubmitting(true);
    setFormError('');
    setStatusMessage('');

    try {
      const result = await requestSignInLink(email);
      setStatusMessage(result.message);
    } catch (error) {
      setFormError(error.message);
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
        <form onSubmit={IS_LOCAL_PREVIEW ? handlePasswordSubmit : handleLinkRequest}>
          <label htmlFor="email">Email address</label>
          <input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
          {IS_LOCAL_PREVIEW ? (
            <>
              <label htmlFor="password">Password</label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </>
          ) : null}
          <div className="form-actions">
            {IS_LOCAL_PREVIEW ? (
              <>
                <button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? 'Signing in' : 'Sign in'}
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  disabled={isSubmitting || !email}
                  onClick={handleLinkRequest}
                >
                  Send link
                </button>
              </>
            ) : (
              <button type="submit" disabled={isSubmitting || !email}>
                {isSubmitting ? 'Sending link' : 'Send link'}
              </button>
            )}
          </div>
        </form>
        {statusMessage ? <p className="notice">{statusMessage}</p> : null}
        {errorMessage || formError ? (
          <p className="error">{formError || errorMessage}</p>
        ) : null}
      </section>
    </main>
  );
}
