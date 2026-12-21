import {
  createTask,
  deleteTask,
  fetchCapabilities,
  fetchTasks,
  previewLogin,
  requestSignInLink,
  updateTask,
} from '../api.js';

function response({
  ok = true,
  status = 200,
  body = {},
  rejectJson = false,
} = {}) {
  return {
    ok,
    status,
    json: jest.fn(() => (
      rejectJson ? Promise.reject(new Error('not json')) : Promise.resolve(body)
    )),
  };
}

beforeEach(() => {
  global.fetch = jest.fn();
  document.cookie = 'csrf_token=client-csrf-value';
});

test('api client uses relative task routes and csrf headers', async () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004;
   * acceptance_criterion=AC-012; verifies task actions use same-origin API
   * routes with CSRF headers for state-changing requests.
   */
  fetch
    .mockResolvedValueOnce(response({
      body: [{ id: 'task-1', title: 'Review invoice', status: 'open' }],
    }))
    .mockResolvedValueOnce(response({
      body: { id: 'task-2', title: 'Call supplier', status: 'open' },
    }))
    .mockResolvedValueOnce(response({
      body: { id: 'task-2', title: 'Call supplier', status: 'completed' },
    }))
    .mockResolvedValueOnce(response({ status: 204 }));

  await expect(fetchTasks()).resolves.toEqual([
    { id: 'task-1', title: 'Review invoice', status: 'open' },
  ]);
  await expect(createTask('Call supplier')).resolves.toEqual({
    id: 'task-2',
    title: 'Call supplier',
    status: 'open',
  });
  await expect(updateTask('task/2', { status: 'completed' })).resolves.toEqual({
    id: 'task-2',
    title: 'Call supplier',
    status: 'completed',
  });
  await expect(deleteTask('task/2')).resolves.toBeNull();

  expect(fetch).toHaveBeenNthCalledWith(
    1,
    '/api/tasks',
    expect.objectContaining({ credentials: 'same-origin' }),
  );
  expect(fetch).toHaveBeenNthCalledWith(
    2,
    '/api/tasks',
    expect.objectContaining({
      body: JSON.stringify({ title: 'Call supplier' }),
      method: 'POST',
      headers: expect.objectContaining({
        'Content-Type': 'application/json',
        'X-CSRF-Token': 'client-csrf-value',
      }),
    }),
  );
  expect(fetch).toHaveBeenNthCalledWith(
    3,
    '/api/tasks/task%2F2',
    expect.objectContaining({
      body: JSON.stringify({ status: 'completed' }),
      method: 'PATCH',
    }),
  );
  expect(fetch).toHaveBeenNthCalledWith(
    4,
    '/api/tasks/task%2F2',
    expect.objectContaining({ method: 'DELETE' }),
  );
});

test('api client maps sign-in and preview calls without exposing credentials', async () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004;
   * acceptance_criterion=AC-012; verifies sign-in replacement and preview
   * login calls remain relative and return sanitized client-facing messages.
   */
  fetch
    .mockResolvedValueOnce(response())
    .mockResolvedValueOnce(response({ body: { localPreviewLogin: true } }))
    .mockResolvedValueOnce(response({ body: { accountId: 'owner-account' } }))
    .mockRejectedValueOnce(new Error('network unavailable'));

  await expect(requestSignInLink('owner@example.com')).resolves.toEqual({
    message: 'If this address is eligible, we\u2019ll send a fresh sign-in link.',
  });
  await expect(fetchCapabilities()).resolves.toEqual({ localPreviewLogin: true });
  await expect(
    previewLogin('owner@example.com', 'local-login-fixture'),
  ).resolves.toEqual({ accountId: 'owner-account' });
  await expect(fetchCapabilities()).resolves.toEqual({ localPreviewLogin: false });

  expect(fetch).toHaveBeenNthCalledWith(
    1,
    '/api/auth/link',
    expect.objectContaining({
      body: JSON.stringify({ email: 'owner@example.com' }),
      method: 'POST',
    }),
  );
  expect(fetch).toHaveBeenNthCalledWith(2, '/api/capabilities', expect.any(Object));
  expect(fetch).toHaveBeenNthCalledWith(
    3,
    '/api/preview/login',
    expect.objectContaining({
      body: JSON.stringify({
        email: 'owner@example.com',
        password: 'local-login-fixture',
      }),
      method: 'POST',
    }),
  );
});

test('api client turns service errors into safe user messages', async () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-004;
   * acceptance_criterion=AC-012; verifies auth, CSRF, validation, service and
   * fallback errors expose only safe messages to the UI.
   */
  fetch
    .mockResolvedValueOnce(response({ ok: false, status: 401, body: {} }))
    .mockResolvedValueOnce(response({ ok: false, status: 403, body: {} }))
    .mockResolvedValueOnce(response({
      ok: false,
      status: 422,
      body: { detail: 'Title is required.' },
    }))
    .mockResolvedValueOnce(response({ ok: false, status: 500, rejectJson: true }))
    .mockResolvedValueOnce(response({ ok: false, status: 418, body: {} }));

  await expect(fetchTasks()).rejects.toThrow('Sign in is required.');
  await expect(fetchTasks()).rejects.toThrow(
    'This request could not be verified. Refresh and try again.',
  );
  await expect(createTask('')).rejects.toThrow('Title is required.');
  await expect(fetchTasks()).rejects.toThrow(
    'The service is temporarily unavailable. Try again in a moment.',
  );
  await expect(fetchTasks()).rejects.toThrow('The request could not be completed.');
});
