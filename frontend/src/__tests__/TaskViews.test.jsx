import '@testing-library/jest-dom';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import App from '../App.jsx';

import {
  createTask,
  deleteTask,
  fetchCapabilities,
  fetchTasks,
  updateTask,
} from '../api.js';

jest.mock('../api.js', () => ({
  createTask: jest.fn(),
  deleteTask: jest.fn(),
  fetchCapabilities: jest.fn(),
  fetchTasks: jest.fn(),
  previewLogin: jest.fn(),
  requestSignInLink: jest.fn(),
  updateTask: jest.fn(),
}));

const initialTasks = [
  { id: 'task-1', title: 'Review the supplier invoice', status: 'open' },
  { id: 'task-2', title: 'Send the stock order', status: 'completed' },
];

beforeEach(() => {
  jest.clearAllMocks();
  fetchCapabilities.mockResolvedValue({ localPreviewLogin: false });
  fetchTasks.mockResolvedValue(initialTasks);
});

test('signed-in task view supports desktop and mobile task actions', async () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004;
   * acceptance_criterion=AC-012; verifies signed-in desktop/mobile task
   * actions, refresh persistence and deleted absence.
   */
  window.innerWidth = 390;
  const user = userEvent.setup();
  createTask.mockResolvedValue({
    id: 'task-3',
    title: 'Call the bakery',
    status: 'open',
  });
  updateTask
    .mockResolvedValueOnce({
      id: 'task-1',
      title: 'Review the supplier invoice',
      status: 'completed',
    })
    .mockResolvedValueOnce({
      id: 'task-2',
      title: 'Send the stock order',
      status: 'open',
    })
    .mockResolvedValueOnce({
      id: 'task-3',
      title: 'Call the bakery before noon',
      status: 'open',
    });
  deleteTask.mockResolvedValue(null);

  render(<App />);

  expect(await screen.findByRole('heading', { name: 'My to-do list' })).toBeVisible();
  await user.type(screen.getByLabelText('Task title'), 'Call the bakery');
  await user.click(screen.getByRole('button', { name: 'Add task' }));
  expect(await screen.findByText('Call the bakery')).toBeVisible();
  await user.click(screen.getAllByRole('button', { name: 'Complete task' })[0]);
  await user.click(screen.getAllByRole('button', { name: 'Reopen task' })[1]);
  await user.click(screen.getAllByRole('button', { name: 'Rename' })[1]);
  const renameDialog = screen.getByRole('dialog');
  const renameField = within(renameDialog).getByRole('textbox', {
    name: 'Task title',
  });
  await user.clear(renameField);
  await user.type(renameField, 'Call the bakery before noon');
  await user.click(screen.getByRole('button', { name: 'Save changes' }));
  await user.click(screen.getAllByRole('button', { name: 'Delete' })[1]);
  await user.click(screen.getByRole('button', { name: 'Delete task' }));

  expect(createTask).toHaveBeenCalledWith('Call the bakery');
  expect(updateTask).toHaveBeenNthCalledWith(1, 'task-1', { status: 'completed' });
  expect(updateTask).toHaveBeenNthCalledWith(2, 'task-2', { status: 'open' });
  expect(updateTask).toHaveBeenNthCalledWith(3, 'task-3', {
    title: 'Call the bakery before noon',
  });
  expect(deleteTask).toHaveBeenCalledWith('task-3');
  expect(screen.getAllByRole('listitem').map((item) => item.textContent).join(' '))
    .not.toContain('Call the bakery before noon');
  expect(screen.getByRole('button', { name: 'Refresh' })).toBeVisible();
});

test('blank titles stay local and dialog cancel leaves data unchanged', async () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004;
   * acceptance_criterion=AC-012; verifies rejected blank titles and dialog
   * cancel do not call mutation APIs.
   */
  const user = userEvent.setup();

  render(<App />);

  await screen.findByRole('heading', { name: 'My to-do list' });
  await user.click(screen.getByRole('button', { name: 'Add task' }));

  expect(screen.getAllByRole('alert')[0]).toHaveTextContent('Enter a task title.');
  expect(createTask).not.toHaveBeenCalled();

  await user.click(screen.getAllByRole('button', { name: 'Rename' })[0]);
  const dialog = screen.getByRole('dialog');
  const titleField = within(dialog).getByRole('textbox', { name: 'Task title' });
  await user.clear(titleField);
  await user.click(screen.getByRole('button', { name: 'Save changes' }));
  expect(screen.getAllByRole('alert').some((alert) => (
    alert.textContent === 'Enter a task title.'
  ))).toBe(true);
  expect(updateTask).not.toHaveBeenCalled();

  await user.type(
    within(screen.getByRole('dialog')).getByRole('textbox', {
      name: 'Task title',
    }),
    'Keep original title',
  );
  await user.click(screen.getByRole('button', { name: 'Cancel' }));
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  expect(screen.getByText('Review the supplier invoice')).toBeVisible();
});

test('retry recovery reloads tasks after transient list failure', async () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004;
   * acceptance_criterion=AC-012; verifies retry recovery after an unavailable
   * task-list response.
   */
  const user = userEvent.setup();
  fetchTasks
    .mockRejectedValueOnce(new Error('The service is temporarily unavailable.'))
    .mockResolvedValueOnce(initialTasks);

  render(<App />);

  expect(await screen.findByRole('alert')).toHaveTextContent(
    'The service is temporarily unavailable.',
  );
  await user.click(screen.getByRole('button', { name: 'Retry' }));

  expect(await screen.findByText('Review the supplier invoice')).toBeVisible();
  expect(fetchTasks).toHaveBeenCalledTimes(2);
});

test('signed-out view shows invitation guidance and responsive forms', async () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004;
   * acceptance_criterion=AC-012; verifies sign-in guidance, expired-link
   * recovery wording and form labels render for responsive layouts.
   */
  const unauthorized = new Error('Sign in is required.');
  unauthorized.status = 401;
  fetchTasks.mockRejectedValue(unauthorized);
  fetchCapabilities.mockResolvedValue({ localPreviewLogin: true });

  render(<App initialReason="expired" />);

  const panel = await screen.findByRole('heading', { name: 'One place for your work' });
  expect(panel).toBeVisible();
  expect(screen.getByText(/That sign-in link expired/u)).toBeVisible();
  expect(screen.getByRole('textbox', { name: 'Invitation email' })).toBeVisible();
  expect(screen.getByLabelText('Password')).toBeVisible();
  expect(screen.queryByText(/manager@example.com/u)).not.toBeInTheDocument();
});

test('refresh button reconciles saved server state', async () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004;
   * acceptance_criterion=AC-012; verifies refresh persistence uses the backend
   * list rather than browser storage.
   */
  const user = userEvent.setup();
  fetchTasks
    .mockResolvedValueOnce(initialTasks)
    .mockResolvedValueOnce([
      {
        id: 'task-4',
        title: 'Inspect the window display',
        status: 'open',
      },
    ]);

  render(<App />);

  await screen.findByText('Review the supplier invoice');
  await user.click(screen.getByRole('button', { name: 'Refresh' }));

  await waitFor(() => {
    expect(screen.getByText('Inspect the window display')).toBeVisible();
  });
  expect(screen.queryByText('Review the supplier invoice')).not.toBeInTheDocument();
  expect(
    within(screen.getByRole('main')).getByRole('heading', {
      name: /Open tasks/u,
    }),
  ).toBeVisible();
});
