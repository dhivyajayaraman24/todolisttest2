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
