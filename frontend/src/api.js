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
  return response.json();
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...(options.method && options.method !== 'GET'
        ? { 'X-CSRF-Token': readCookie('csrf_token') }
        : {}),
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    const error = new Error('The request could not be completed.');
    error.status = response.status;
    throw error;
  }

  return parseJsonResponse(response);
}

export async function requestSignInLink(email) {
  const response = await fetch('/api/auth/link', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ email }),
  });

  if (!response.ok) {
    throw new Error('The request could not be sent.');
  }

  return response.json();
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
