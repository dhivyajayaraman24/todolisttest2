import { useState } from 'react';

import { createTask, deleteTask, updateTask } from './api.js';
import TaskDialog from './TaskDialog.jsx';

export default function TaskList({ tasks, onTasksChange, onReload, errorMessage }) {
  const [newTitle, setNewTitle] = useState('');
  const [editingTask, setEditingTask] = useState(null);
  const [actionError, setActionError] = useState('');
  const openTasks = tasks.filter((task) => task.status === 'open');
  const completedTasks = tasks.filter((task) => task.status === 'completed');

  async function handleCreate(event) {
    event.preventDefault();
    setActionError('');
    try {
      const created = await createTask(newTitle);
      onTasksChange([...tasks, created]);
      setNewTitle('');
    } catch (error) {
      setActionError(error.message);
    }
  }

  async function handleStatus(task, status) {
    setActionError('');
    try {
      const updated = await updateTask(task.id, { status });
      onTasksChange(tasks.map((item) => (item.id === task.id ? updated : item)));
    } catch (error) {
      setActionError(error.message);
    }
  }

  async function handleDelete(task) {
    setActionError('');
    try {
      await deleteTask(task.id);
      onTasksChange(tasks.filter((item) => item.id !== task.id));
    } catch (error) {
      setActionError(error.message);
    }
  }

  async function handleRename(title) {
    const updated = await updateTask(editingTask.id, { title });
    onTasksChange(tasks.map((item) => (item.id === updated.id ? updated : item)));
    setEditingTask(null);
  }

  return (
    <section className="task-panel" aria-labelledby="task-title">
      <div className="task-header">
        <div>
          <p className="eyebrow">My to-do list</p>
          <h1 id="task-title">Tasks</h1>
        </div>
        <button type="button" className="secondary-button" onClick={onReload}>
          Refresh
        </button>
      </div>
      <form className="add-task-form" onSubmit={handleCreate}>
        <label htmlFor="new-task">Add a task</label>
        <div className="form-row">
          <input
            id="new-task"
            value={newTitle}
            onChange={(event) => setNewTitle(event.target.value)}
            required
          />
          <button type="submit">Add</button>
        </div>
      </form>
      <TaskSection
        title="Open"
        tasks={openTasks}
        emptyText="No open tasks."
        onRename={setEditingTask}
        onDelete={handleDelete}
        onStatus={handleStatus}
      />
      <TaskSection
        title="Completed"
        tasks={completedTasks}
        emptyText="No completed tasks."
        onRename={setEditingTask}
        onDelete={handleDelete}
        onStatus={handleStatus}
      />
      {errorMessage || actionError ? (
        <p className="error">{actionError || errorMessage}</p>
      ) : null}
      {editingTask ? (
        <TaskDialog
          task={editingTask}
          onCancel={() => setEditingTask(null)}
          onSave={handleRename}
        />
      ) : null}
    </section>
  );
}

function TaskSection({
  title,
  tasks,
  emptyText,
  onRename,
  onDelete,
  onStatus,
}) {
  return (
    <section className="task-section" aria-labelledby={`${title}-tasks`}>
      <h2 id={`${title}-tasks`}>{title}</h2>
      {tasks.length === 0 ? <p className="empty-state">{emptyText}</p> : null}
      <ul className="task-items">
        {tasks.map((task) => (
          <li key={task.id} className="task-item">
            <span>{task.title}</span>
            <div className="task-actions">
              <button
                type="button"
                className="secondary-button"
                onClick={() => onRename(task)}
              >
                Rename
              </button>
              <button
                type="button"
                className="secondary-button"
                onClick={() => onStatus(
                  task,
                  task.status === 'open' ? 'completed' : 'open',
                )}
              >
                {task.status === 'open' ? 'Complete' : 'Reopen'}
              </button>
              <button
                type="button"
                className="danger-button"
                onClick={() => onDelete(task)}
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
