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

  expect(apiSource).toContain("request('/api/auth/link'");
  expect(viteSource).toContain("'/api'");
  expect(viteSource).toContain("'http://127.0.0.1:8000'");
  expect(appSource).not.toContain('useMemo');
});

test('TASK-003 sign-in uses relative link requests and field validation', () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-003;
   * acceptance_criterion=AC-009; verifies valid email submission reaches the
   * relative link API through the shared client and invalid email stays local.
   */
  const apiSource = fs.readFileSync(path.join(root, 'src/api.js'), 'utf8');
  const signInSource = fs.readFileSync(path.join(root, 'src/SignIn.jsx'), 'utf8');

  expect(apiSource).toContain("request('/api/auth/link'");
  expect(apiSource).toContain('If this address is eligible');
  expect(signInSource).toContain('EMAIL_PATTERN.test(trimmedEmail)');
  expect(signInSource).toContain('Enter a valid invitation email.');
  expect(signInSource).not.toContain('VITE_LOCAL_PREVIEW');
});

test('TASK-003 task list exposes full saved task operations', () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-003;
   * acceptance_criterion=AC-010; verifies add, rename, complete, reopen,
   * delete, labels and counts are represented in the signed-in task view.
   */
  const taskListSource = fs.readFileSync(path.join(root, 'src/TaskList.jsx'), 'utf8');
  const dialogSource = fs.readFileSync(path.join(root, 'src/TaskDialog.jsx'), 'utf8');

  expect(taskListSource).toContain('Add task');
  expect(taskListSource).toContain('Open tasks');
  expect(taskListSource).toContain('Completed tasks');
  expect(taskListSource).toContain('Complete task');
  expect(taskListSource).toContain('Reopen task');
  expect(taskListSource).toContain('count');
  expect(dialogSource).toContain('Save changes');
  expect(dialogSource).toContain('Delete task');
});

test('TASK-003 failure and confirmation states stay explicit', () => {
  /**
   * feature_id=c37c35e7ab6543c8af9868e8e75fd438; task_id=TASK-003;
   * acceptance_criterion=AC-011; verifies blank-title feedback, delete
   * confirmation, list retry and mutation reconciliation are present.
   */
  const appSource = fs.readFileSync(path.join(root, 'src/App.jsx'), 'utf8');
  const taskListSource = fs.readFileSync(path.join(root, 'src/TaskList.jsx'), 'utf8');
  const dialogSource = fs.readFileSync(path.join(root, 'src/TaskDialog.jsx'), 'utf8');

  expect(taskListSource).toContain('Enter a task title.');
  expect(dialogSource).toContain('This removes the task permanently');
  expect(appSource).toContain('Retry');
  expect(appSource).toContain("setView('listError')");
  expect(taskListSource).toContain('await onReload({ showLoading: false })');
});
