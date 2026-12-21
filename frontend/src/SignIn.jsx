import { useRef, useState } from 'react';

import { previewLogin, requestSignInLink } from './api.js';

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export default function SignIn({
  guidance,
  errorMessage,
  headingRef,
  localPreviewLogin,
  onSignedIn,
}) {
  const [email, setEmail] = useState('');
  const [previewEmail, setPreviewEmail] = useState('');
  const [password, setPassword] = useState('');
  const [statusMessage, setStatusMessage] = useState('');
  const [fieldError, setFieldError] = useState('');
  const [formError, setFormError] = useState(errorMessage);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isPreviewSubmitting, setIsPreviewSubmitting] = useState(false);
  const emailRef = useRef(null);

  async function handlePasswordSubmit(event) {
    event.preventDefault();
    setIsPreviewSubmitting(true);
    setFormError('');
    setStatusMessage('');

    try {
      await previewLogin(previewEmail.trim(), password);
      await onSignedIn();
    } catch {
      setFormError('Preview sign-in failed. Check the address and password.');
    } finally {
      setIsPreviewSubmitting(false);
    }
  }

  async function handleLinkRequest(event) {
    event.preventDefault();
    const trimmedEmail = email.trim();
    if (!EMAIL_PATTERN.test(trimmedEmail)) {
      setFieldError('Enter a valid invitation email.');
      setStatusMessage('');
      setFormError('');
      emailRef.current?.focus();
      return;
    }

    setIsSubmitting(true);
    setFieldError('');
    setFormError('');
    setStatusMessage('');

    try {
      const result = await requestSignInLink(trimmedEmail);
      setStatusMessage(result.message);
    } catch {
      setFormError('Sign-in delivery is temporarily unavailable. Try again soon.');
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleEmailChange(event) {
    setEmail(event.target.value);
    setFieldError('');
    setFormError('');
  }

  return (
    <section className="signin-panel" aria-labelledby="signin-title">
      <div className="signin-intro">
        <p className="eyebrow">Invitation only</p>
        <h1 id="signin-title" ref={headingRef} tabIndex="-1">
          One place for your work
        </h1>
        <p className="guidance">
          {guidance} Use the invitation email your workspace owner approved.
        </p>
        <div className="signin-illustration" aria-hidden="true">
          <span className="illustration-check">✓</span>
          <span className="illustration-lines" />
          <span className="illustration-lock" />
        </div>
      </div>
      <div className="signin-forms">
        <form onSubmit={handleLinkRequest} noValidate>
          <label htmlFor="email">Invitation email</label>
          <input
            id="email"
            ref={emailRef}
            name="email"
            type="email"
            autoComplete="email"
            value={email}
            aria-describedby={fieldError ? 'email-error' : undefined}
            aria-invalid={fieldError ? 'true' : 'false'}
            onChange={handleEmailChange}
          />
          {fieldError ? (
            <p id="email-error" className="field-error" role="alert">
              {fieldError}
            </p>
          ) : null}
          <div className="form-actions">
            <button type="submit" disabled={isSubmitting}>
              {isSubmitting ? 'Requesting link' : 'Request a fresh link'}
            </button>
          </div>
        </form>
        {localPreviewLogin ? (
          <form className="preview-login" onSubmit={handlePasswordSubmit}>
            <h2>Local preview sign-in</h2>
            <label htmlFor="preview-email">Local preview email</label>
            <input
              id="preview-email"
              name="preview-email"
              type="email"
              autoComplete="email"
              value={previewEmail}
              onChange={(event) => setPreviewEmail(event.target.value)}
              required
            />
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
            <div className="form-actions">
              <button type="submit" disabled={isPreviewSubmitting}>
                {isPreviewSubmitting ? 'Signing in' : 'Sign in'}
              </button>
            </div>
          </form>
        ) : null}
      </div>
      <div className="signin-feedback" aria-live="polite">
        {statusMessage ? <p className="notice">{statusMessage}</p> : null}
        {errorMessage || formError ? (
          <p className="error" role="alert">
            {formError || errorMessage}
          </p>
        ) : null}
      </div>
    </section>
  );
}
