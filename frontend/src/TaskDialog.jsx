import { useState } from 'react';

export default function TaskDialog({ task, onCancel, onSave }) {
  const [title, setTitle] = useState(task.title);
  const [isSaving, setIsSaving] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setIsSaving(true);
    setErrorMessage('');

    try {
      await onSave(title);
    } catch (error) {
      setErrorMessage(error.message);
      setIsSaving(false);
    }
  }

  return (
    <div className="dialog-backdrop" role="presentation">
      <section
        className="dialog"
        aria-labelledby="edit-task-title"
        role="dialog"
        aria-modal="true"
      >
        <h2 id="edit-task-title">Rename task</h2>
        <form onSubmit={handleSubmit}>
          <label htmlFor="task-title">Task title</label>
          <input
            id="task-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            required
            autoFocus
          />
          <div className="form-actions">
            <button type="submit" disabled={isSaving}>
              {isSaving ? 'Saving' : 'Save'}
            </button>
            <button
              type="button"
              className="secondary-button"
              onClick={onCancel}
              disabled={isSaving}
            >
              Cancel
            </button>
          </div>
        </form>
        {errorMessage ? <p className="error">{errorMessage}</p> : null}
      </section>
    </div>
  );
}
