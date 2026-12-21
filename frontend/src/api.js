const GENERIC_LINK_ACKNOWLEDGEMENT =
  'If this address is eligible, we\u2019ll send a fresh sign-in link.';

function readCookie(name) {
  const prefix = `${name}=`;
  const cookie = document.cookie
    .split('; ')
    .find((item) => item.startsWith(prefix));
  return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : '';
}

async function parseJsonResponse(response) {
  if (response.status === 204) {
    return null;
  }

  try {
    return await response.json();
  } catch {
    return null;
  }
}

function messageForStatus(status, fallback) {
  if (status === 401) {
    return 'Sign in is required.';
  }
  if (status === 403) {
    return 'This request could not be verified. Refresh and try again.';
  }
  if (status === 422) {
    return fallback || 'Check the highlighted fields and try again.';
  }
  if (status >= 500) {
    return 'The service is temporarily unavailable. Try again in a moment.';
  }
  return fallback || 'The request could not be completed.';
}

async function request(path, options = {}) {
  const method = options.method || 'GET';
  const response = await fetch(path, {
    ...options,
    credentials: 'same-origin',
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...(method !== 'GET' ? { 'X-CSRF-Token': readCookie('csrf_token') } : {}),
      ...(options.headers || {}),
    },
  });
  const body = await parseJsonResponse(response);

  if (!response.ok) {
    const detail = typeof body?.detail === 'string' ? body.detail : '';
    const error = new Error(messageForStatus(response.status, detail));
    error.status = response.status;
    throw error;
  }

  return body;
}

export async function fetchCapabilities() {
  try {
    const capabilities = await request('/api/capabilities');
    return {
      localPreviewLogin: capabilities?.localPreviewLogin === true,
    };
  } catch {
    return { localPreviewLogin: false };
  }
}

export async function requestSignInLink(email) {
  await request('/api/auth/link', {
    method: 'POST',
    body: JSON.stringify({ email }),
  });
  return {
    message: GENERIC_LINK_ACKNOWLEDGEMENT,
  };
}

export async function previewLogin(email, password) {
  return request('/api/preview/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export async function fetchTasks() {
  return request('/api/tasks');
}

export async function createTask(title) {
  return request('/api/tasks', {
    method: 'POST',
    body: JSON.stringify({ title }),
  });
}

export async function updateTask(id, changes) {
  return request(`/api/tasks/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    body: JSON.stringify(changes),
  });
}

export async function deleteTask(id) {
  return request(`/api/tasks/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  });
}
