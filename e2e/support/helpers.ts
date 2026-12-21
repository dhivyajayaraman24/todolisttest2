import { expect, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

export const PREVIEW_PASSWORD = 'playwright-password';

const e2eRoot = path.resolve(__dirname, '..');
const seedPath = path.join(
  e2eRoot,
  'fixtures',
  'feat-001-private-to-do-list-with-login.seed.json',
);
const seed = JSON.parse(fs.readFileSync(seedPath, 'utf-8'));

export function resetSeedDatabase() {
  const python = process.env.PYTHON || 'python';
  execFileSync(python, [path.join(e2eRoot, 'support', 'seed_preview.py')], {
    cwd: e2eRoot,
    stdio: 'inherit',
  });
}

export function scenario(facId: string) {
  return seed.scenarios[facId];
}

export function account(id: string) {
  return seed.accounts.find((item: { id: string }) => item.id === id);
}

export async function signInWithPreview(page: Page, email: string) {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'One place for your work' })).toBeVisible();
  await page.getByLabel('Local preview email').fill(email);
  await page.getByLabel('Password').fill(PREVIEW_PASSWORD);
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByRole('heading', { name: 'My to-do list' })).toBeVisible();
}

export async function signInWithPreviewRequest(page: Page, email: string) {
  const response = await page.request.post('/api/preview/login', {
    data: { email, password: PREVIEW_PASSWORD },
  });
  await expect(response).toBeOK();
}

export function taskSection(page: Page, name: 'Open tasks' | 'Completed tasks') {
  return page.getByRole('region', { name: new RegExp(`^${name} \\(`) });
}

export function taskItem(page: Page, sectionName: 'Open tasks' | 'Completed tasks', title: string) {
  return taskSection(page, sectionName).getByRole('listitem').filter({ hasText: title });
}

export async function expectTaskInSection(
  page: Page,
  sectionName: 'Open tasks' | 'Completed tasks',
  title: string,
  badge: 'Open' | 'Completed',
) {
  const item = taskItem(page, sectionName, title);
  await expect(item).toBeVisible();
  await expect(item.getByText(badge, { exact: true })).toBeVisible();
}

export async function expectTaskNotInSection(
  page: Page,
  sectionName: 'Open tasks' | 'Completed tasks',
  title: string,
) {
  await expect(taskItem(page, sectionName, title)).toHaveCount(0);
}

export async function addTask(page: Page, title: string) {
  await page.getByLabel('Task title').fill(title);
  await page.getByRole('button', { name: 'Add task' }).click();
}

export async function requestFreshLink(page: Page, email: string) {
  await page.getByLabel('Invitation email').fill(email);
  await page.getByRole('button', { name: 'Request a fresh link' }).click();
}

export async function openInvitation(page: Page, proof: string) {
  await page.goto(`http://127.0.0.1:8000/api/auth/callback?proof=${encodeURIComponent(proof)}`);
}

export function viewportSize(viewport: 'desktop' | 'mobile') {
  return viewport === 'desktop'
    ? { width: 1280, height: 800 }
    : { width: 390, height: 844 };
}
