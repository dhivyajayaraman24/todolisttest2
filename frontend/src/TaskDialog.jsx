import { useEffect, useId, useRef, useState } from 'react';

export default function TaskDialog({ mode, task, onCancel, onConfirm }) {
  const [title, setTitle] = useState(task.title);
  const [isPending, setIsPending] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const dialogRef = useRef(null);
  const titleRef = useRef(null);
  const cancelRef = useRef(null);
  const titleInputId = useId();
  const titleErrorId = useId();
  const isDelete = mode === 'delete';

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage('');
    const trimmedTitle = title.trim();

    if (!isDelete && !trimmedTitle) {
      setErrorMessage('Enter a task title.');
      titleRef.current?.focus();
      return;
    }

    setIsPending(true);

    try {
      await onConfirm(isDelete ? undefined : trimmedTitle);
    } catch (error) {
      setErrorMessage(error.message);
      setIsPending(false);
    }
  }

  useEffect(() => {
    if (isDelete) {
      cancelRef.current?.focus();
      return;
    }
    titleRef.current?.focus();
    titleRef.current?.select();
  }, [isDelete]);

  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key === 'Escape') {
        event.preventDefault();
        if (isPending) {
          return;
        }
        onCancel();
        return;
      }

      if (event.key !== 'Tab') {
        return;
      }

      const focusable = dialogRef.current?.querySelectorAll(
        'button:not([disabled]), input:not([disabled])',
      );
      if (!focusable || focusable.length === 0) {
        return;
      }

      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }

    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [isPending, onCancel]);

  return (
    <div className="dialog-backdrop" role="presentation">
      <section
        ref={dialogRef}
        className="dialog"
        aria-labelledby="task-dialog-title"
        aria-describedby={isDelete ? 'delete-task-description' : undefined}
        role="dialog"
        aria-modal="true"
      >
        <h2 id="task-dialog-title">
          {isDelete ? `Delete "${task.title}"?` : 'Rename task'}
        </h2>
        <form onSubmit={handleSubmit}>
          {isDelete ? (
            <p id="delete-task-description" className="dialog-copy">
              This removes the task permanently from your private list.
            </p>
          ) : (
            <>
              <label htmlFor={titleInputId}>Task title</label>
              <input
                id={titleInputId}
                ref={titleRef}
                value={title}
                aria-describedby={errorMessage ? titleErrorId : undefined}
                aria-invalid={errorMessage ? 'true' : 'false'}
                onChange={(event) => {
                  setTitle(event.target.value);
                  setErrorMessage('');
                }}
              />
            </>
          )}
          {errorMessage ? (
            <p id={titleErrorId} className="field-error" role="alert">
              {errorMessage}
            </p>
          ) : null}
          <div className="form-actions">
            <button
              type="submit"
              className={isDelete ? 'danger-button' : undefined}
              disabled={isPending}
            >
              {buttonText(isDelete, isPending)}
            </button>
            <button
              ref={cancelRef}
              type="button"
              className="secondary-button"
              onClick={onCancel}
              disabled={isPending}
            >
              Cancel
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function buttonText(isDelete, isPending) {
  if (isDelete) {
    return isPending ? 'Deleting task' : 'Delete task';
  }
  return isPending ? 'Saving changes' : 'Save changes';
}
