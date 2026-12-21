const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');

test('frontend keeps TASK-001 preview and API contracts', () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-001;
   * acceptance_criterion=AC-001; verifies React uses relative /api calls and
   * the Vite development proxy points /api to the FastAPI process.
   */
  const apiSource = fs.readFileSync(path.join(root, 'src/api.js'), 'utf8');
  const appSource = fs.readFileSync(path.join(root, 'src/App.jsx'), 'utf8');
  const viteSource = fs.readFileSync(path.join(root, 'vite.config.js'), 'utf8');

  expect(apiSource).toContain("fetch('/api/auth/link'");
  expect(viteSource).toContain("'/api'");
  expect(viteSource).toContain("'http://127.0.0.1:8000'");
  expect(appSource).not.toContain('useMemo');
});
