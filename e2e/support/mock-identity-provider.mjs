import http from 'node:http';

const port = 8010;
const sessions = new Map();

const proofResponses = new Map([
  [
    'link-project-lead-valid-unused',
    { status: 'established', accountId: 'acct-project-lead' },
  ],
  ['link-analyst-expired', { status: 'expired' }],
  ['link-analyst-used', { status: 'used' }],
  [
    'link-analyst-replacement',
    { status: 'established', accountId: 'acct-analyst' },
  ],
]);

const server = http.createServer(async (request, response) => {
  const url = new URL(request.url || '/', `http://${request.headers.host}`);

  if (request.method === 'GET' && url.pathname === '/health') {
    sendJson(response, 200, { status: 'ok' });
    return;
  }

  if (request.method === 'POST' && url.pathname === '/callbacks/exchange') {
    const body = await readJson(request);
    const proof = typeof body.proof === 'string' ? body.proof : '';
    const result = proofResponses.get(proof) || { status: 'invalid' };
    if (result.status === 'established') {
      const sessionId = `session-${proof}`;
      sessions.set(sessionId, result.accountId);
      sendJson(response, 200, {
        status: 'established',
        accountId: result.accountId,
        sessionId,
        csrfToken: `csrf-${proof}`,
      });
      return;
    }
    sendJson(response, 200, result);
    return;
  }

  if (request.method === 'POST' && url.pathname === '/sessions/verify') {
    const body = await readJson(request);
    const accountId = sessions.get(body.sessionId);
    sendJson(response, 200, accountId ? { active: true, accountId } : { active: false });
    return;
  }

  if (request.method === 'POST' && url.pathname === '/invitations/fresh-link') {
    sendJson(response, 200, { ok: true });
    return;
  }

  sendJson(response, 404, { error: 'not found' });
});

server.listen(port, '127.0.0.1');

function sendJson(response, statusCode, payload) {
  response.writeHead(statusCode, { 'Content-Type': 'application/json' });
  response.end(JSON.stringify(payload));
}

function readJson(request) {
  return new Promise((resolve) => {
    let raw = '';
    request.setEncoding('utf8');
    request.on('data', (chunk) => {
      raw += chunk;
    });
    request.on('end', () => {
      try {
        resolve(raw ? JSON.parse(raw) : {});
      } catch {
        resolve({});
      }
    });
  });
}
