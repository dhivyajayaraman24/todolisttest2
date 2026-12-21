import { useRef, useState } from 'react';

import { createTask, deleteTask, updateTask } from './api.js';
import TaskDialog from './TaskDialog.jsx';

export default function TaskList({
  tasks,
  headingRef,
  onTasksChange,
  onReload,
  onSessionLost,
}) {
  const [newTitle, setNewTitle] = useState('');
  const [fieldError, setFieldError] = useState('');
  const [actionError, setActionError] = useState('');
  const [statusMessage, setStatusMessage] = useState('');
  const [dialogState, setDialogState] = useState(null);
  const [pendingKey, setPendingKey] = useState('');
  const composerRef = useRef(null);
  const openHeadingRef = useRef(null);
  const completedHeadingRef = useRef(null);
  const actionRefs = useRef(new Map());
  const openTasks = tasks.filter((task) => task.status === 'open');
  const completedTasks = tasks.filter((task) => task.status === 'completed');

  async function handleCreate(event) {
    event.preventDefault();
    const title = newTitle.trim();
    setActionError('');
    setStatusMessage('');
    if (!title) {
      setFieldError('Enter a task title.');
      composerRef.current?.focus();
      return;
    }

    setPendingKey('create');
    try {
      const created = await createTask(title);
      onTasksChange((currentTasks) => [...currentTasks, created]);
      setNewTitle('');
      setFieldError('');
      setStatusMessage(`Added "${created.title}".`);
    } catch (error) {
      await handleMutationError(error);
    } finally {
      setPendingKey('');
    }
  }

  async function handleStatus(task, status) {
    setActionError('');
    setStatusMessage('');
    setPendingKey(`status:${task.id}`);
    try {
      const updated = await updateTask(task.id, { status });
      onTasksChange((currentTasks) => currentTasks.map((item) => (
        item.id === task.id ? updated : item
      )));
      setStatusMessage(
        status === 'completed'
          ? `Completed "${updated.title}".`
          : `Reopened "${updated.title}".`,
      );
      focusLater(`status:${task.id}`);
    } catch (error) {
      await handleMutationError(error);
    } finally {
      setPendingKey('');
    }
  }

  async function confirmDelete() {
    const task = dialogState.task;
    setActionError('');
    setStatusMessage('');
    setPendingKey(`delete:${task.id}`);
    try {
      await deleteTask(task.id);
      onTasksChange((currentTasks) => currentTasks.filter((item) => (
        item.id !== task.id
      )));
      setDialogState(null);
      setStatusMessage(`Deleted "${task.title}".`);
      focusAfterDelete(task);
    } catch (error) {
      await handleMutationError(error);
      throw error;
    } finally {
      setPendingKey('');
    }
  }

  async function confirmRename(title) {
    const task = dialogState.task;
    setActionError('');
    setStatusMessage('');
    setPendingKey(`rename:${task.id}`);
    try {
      const updated = await updateTask(task.id, { title });
      onTasksChange((currentTasks) => currentTasks.map((item) => (
        item.id === updated.id ? updated : item
      )));
      setDialogState(null);
      setStatusMessage(`Saved changes to "${updated.title}".`);
      focusLater(`rename:${task.id}`);
    } catch (error) {
      await handleMutationError(error);
      throw error;
    } finally {
      setPendingKey('');
    }
  }

  async function handleMutationError(error) {
    if (error.status === 401) {
      onSessionLost();
      return;
    }
    setActionError(error.message);
    await onReload({ showLoading: false });
  }

  function openDialog(mode, task, event) {
    setActionError('');
    setStatusMessage('');
    setDialogState({
      mode,
      task,
      opener: event.currentTarget,
    });
  }

  function closeDialog() {
    const opener = dialogState?.opener;
    setDialogState(null);
    opener?.focus();
  }

  function setActionRef(key, element) {
    if (element) {
      actionRefs.current.set(key, element);
    } else {
      actionRefs.current.delete(key);
    }
  }

  function focusLater(key) {
    window.setTimeout(() => {
      actionRefs.current.get(key)?.focus();
    }, 0);
  }

  function focusAfterDelete(task) {
    const group = task.status === 'completed' ? completedTasks : openTasks;
    const taskIndex = group.findIndex((item) => item.id === task.id);
    const neighbor = group[taskIndex + 1] || group[taskIndex - 1];
    window.setTimeout(() => {
      if (neighbor) {
        actionRefs.current.get(`status:${neighbor.id}`)?.focus();
        return;
      }
      const heading =
        task.status === 'completed' ? completedHeadingRef : openHeadingRef;
      heading.current?.focus();
    }, 0);
  }

  return (
    <section className="task-panel" aria-labelledby="task-title">
      <div className="task-header">
        <div>
          <p className="eyebrow">Private workspace</p>
          <h1 id="task-title" ref={headingRef} tabIndex="-1">
            My to-do list
          </h1>
          <p className="guidance">
            Review your notes, then copy anything that needs manual follow-up.
          </p>
        </div>
        <button type="button" className="secondary-button" onClick={onReload}>
          Refresh
        </button>
      </div>
      <form className="add-task-form" onSubmit={handleCreate} noValidate>
        <label htmlFor="new-task">Task title</label>
        <div className="form-row">
          <input
            id="new-task"
            ref={composerRef}
            value={newTitle}
            aria-describedby={fieldError ? 'new-task-error' : undefined}
            aria-invalid={fieldError ? 'true' : 'false'}
            onChange={(event) => {
              setNewTitle(event.target.value);
              setFieldError('');
            }}
          />
          <button type="submit" disabled={pendingKey === 'create'}>
            {pendingKey === 'create' ? 'Adding task' : 'Add task'}
          </button>
        </div>
        {fieldError ? (
          <p id="new-task-error" className="field-error" role="alert">
            {fieldError}
          </p>
        ) : null}
      </form>
      <TaskSection
        title="Open tasks"
        tasks={openTasks}
        count={openTasks.length}
        emptyText="No open tasks yet."
        headingRef={openHeadingRef}
        pendingKey={pendingKey}
        setActionRef={setActionRef}
        onRename={openDialog}
        onDelete={openDialog}
        onStatus={handleStatus}
      />
      <TaskSection
        title="Completed tasks"
        tasks={completedTasks}
        count={completedTasks.length}
        emptyText="Completed tasks will appear here."
        headingRef={completedHeadingRef}
        pendingKey={pendingKey}
        setActionRef={setActionRef}
        onRename={openDialog}
        onDelete={openDialog}
        onStatus={handleStatus}
      />
      <div className="task-feedback" aria-live="polite">
        {statusMessage ? <p className="notice">{statusMessage}</p> : null}
      </div>
      {actionError ? (
        <p className="error" role="alert">
          {actionError}
        </p>
      ) : null}
      {dialogState ? (
        <TaskDialog
          mode={dialogState.mode}
          task={dialogState.task}
          onCancel={closeDialog}
          onConfirm={dialogState.mode === 'delete' ? confirmDelete : confirmRename}
        />
      ) : null}
    </section>
  );
}

function TaskSection({
  title,
  tasks,
  count,
  emptyText,
  headingRef,
  pendingKey,
  setActionRef,
  onRename,
  onDelete,
  onStatus,
}) {
  const headingId = `${title.toLowerCase().replaceAll(' ', '-')}-heading`;

  return (
    <section className="task-section" aria-labelledby={headingId}>
      <h2 id={headingId} ref={headingRef} tabIndex="-1">
        {title} <span className="count">({count})</span>
      </h2>
      {tasks.length === 0 ? <p className="empty-state">{emptyText}</p> : null}
      <ul className="task-items">
        {tasks.map((task) => (
          <li key={task.id} className="task-item">
            <div className="task-content">
              <span
                className={`status-dot ${task.status}`}
                aria-hidden="true"
              />
              <span className="status-text">
                {task.status === 'open' ? 'Open' : 'Completed'}
              </span>
              <span
                className={`task-title ${
                  task.status === 'completed' ? 'is-completed' : ''
                }`}
              >
                {task.title}
              </span>
            </div>
            <div className="task-actions">
              <button
                ref={(element) => setActionRef(`status:${task.id}`, element)}
                type="button"
                className="secondary-button"
                disabled={pendingKey === `status:${task.id}`}
                onClick={() => onStatus(
                  task,
                  task.status === 'open' ? 'completed' : 'open',
                )}
              >
                {task.status === 'open' ? 'Complete task' : 'Reopen task'}
              </button>
              <button
                ref={(element) => setActionRef(`rename:${task.id}`, element)}
                type="button"
                className="secondary-button"
                disabled={pendingKey === `rename:${task.id}`}
                onClick={(event) => onRename('rename', task, event)}
              >
                Rename
              </button>
              <button
                type="button"
                className="danger-button"
                disabled={pendingKey === `delete:${task.id}`}
                onClick={(event) => onDelete('delete', task, event)}
              >
                Delete
              </button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
