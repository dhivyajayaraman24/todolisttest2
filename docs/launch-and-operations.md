# Launch and Operations Checklist

This checklist is the source of truth for inviting all intended users. Do not
mark hosted checks or launch complete until the named owner for each row has
recorded the result in the launch tracker.

## Local Setup

- Frontend: run `npm install` and `npm run dev` from `frontend/`.
- Backend: install `backend/requirements.txt` and run
  `uvicorn api.main:app --host 0.0.0.0 --port 8000` from `backend/`.
- Local preview only: set `LOCAL_PREVIEW=true`,
  `SEED_INITIAL_LOGIN=true`, `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD` and
  `SEED_ADMIN_ROLE`, then run `python -m api.seed_demo_access` from `backend/`.
- Local preview uses one SQLite file when `DATABASE_URL` is absent. Hosted
  staging and production must set managed PostgreSQL through `DATABASE_URL` and
  must not enable local preview routes or credential disclosure.

## Staging and Production Setup

- Route one HTTPS origin per environment, with `/api` sent to FastAPI and all
  other paths sent to React.
- Keep staging and production identity-provider resources, PostgreSQL
  instances, secrets and encryption keys separate.
- Store provider URLs, API keys, database credentials and cookie settings only
  in backend managed secrets.
- Use TLS for browser, provider and PostgreSQL traffic. Keep managed encryption
  at rest enabled for databases and backups.
- Confirm callback URL, cookie `Secure`, `HttpOnly`, `SameSite`, CSRF policy,
  session expiration, invitation expiration, single-use proof behavior,
  replacement-link limits and disabled-session rejection with the managed
  provider in hosted staging.

## Functional Verification

- Invitation flow: validate one unused invitation, one expired invitation, one
  already-used invitation, one replacement-link recovery and one uninvited email.
  The app response must stay generic for link requests and must not expose raw
  provider details, proof values or account status.
- Delivery flow: send real provider invitations or replacement links in staging
  and verify receipt outside the app. Persistent email failure support contact:
  Launch Team Support Lead.
- Task flow: on desktop and mobile, sign in as each authorized test account,
  create a task, reject a blank title, rename, complete, reopen, cancel a
  dialog, delete, refresh and verify the deleted task does not return.
- Access control: confirm signed-out requests fail, uninvited users cannot
  reach tasks, owner and staff accounts cannot list or mutate each other's
  records, out-of-scope IDs look the same as absent IDs, CSRF denial leaves
  records unchanged, provider outage fails closed and disabled sessions are
  rejected.
- Hosted safety: confirm `/api/preview/login` and
  `/api/preview/login-credentials` are unavailable in staging and production.

## Launch Checklist

- Owner records KPI-001 baseline before launch using an external tally of
  missed agreed deadlines. A missed agreed deadline counts even when the task
  is finished later.
- Owner and launch team choose equal-length comparable baseline and post-launch
  windows with the same participants and the same tally definition.
- Owner sets the reduction target after the baseline is collected and before
  invitations are sent.
- Launch team records the separate post-launch external tally plan. No due-date
  instrumentation is added to this app for KPI-001.
- Launch team sends initial invitations through the provider console to the
  owner and all intended staff outside the app.
- Users review their notes/messages and manually copy any still-needed open
  tasks into the new private list.
- Replacement links are requested from the app sign-in screen using the invited
  email. If delivery repeatedly fails, contact the Launch Team Support Lead for
  manual provider-console support.

## Monitoring and Response

- Monitor availability, request latency, service error rate, identity-provider
  dependency health and database connection health where the platform exposes
  them.
- Alerts must route to the named launch responders before launch.
- Use content-free correlation IDs and built-in platform tracing where
  available. Do not log task titles, task bodies, raw email addresses, links,
  proof values, tokens or cookies.
- Before rollout, run the agreed staging workload with live identity checks,
  validate probe and alert delivery, then compare production metrics to staging
  over the agreed windows.

### Monitoring Open Decisions

| Decision | Owner | Deadline | Status |
| --- | --- | --- | --- |
| Final availability target | Launch team lead | Before staging workload starts | Open |
| Latency percentile and limit | Implementation lead | Before staging workload starts | Open |
| Probe scope and window | Operations lead | Before alert routing test | Open |
| Alert thresholds | Operations lead | Before alert routing test | Open |
| Primary and backup responders | Launch team lead | Before invitations are sent | Open |

## Recovery, Purge and Retention

- Enable managed PostgreSQL point-in-time recovery before production launch.
- In isolated staging, restore test data to an agreed point in time. Measure
  time to application recovery against RTO and measure the gap between incident
  time and latest recovered write against RPO.
- Reconcile restored data against retained offboarding evidence before use.
  Disabled accounts must remain inaccessible and purged tasks must not return
  to active use.
- Purge requires an authorized operator, target account ID, confirmed disabled
  account, elapsed recovery window and checklist evidence. Purge audit records
  operator, target account ID, time and outcome only.

### Recovery and Retention Open Decisions

| Decision | Owner | Deadline | Status |
| --- | --- | --- | --- |
| Supported PostgreSQL version | Implementation lead | Before staging database provisioning | Open |
| Recovery window and RTO/RPO targets | Owner and launch team lead | Before restore rehearsal | Open |
| Backup expiry | Operations lead | Before production database provisioning | Open |
| Account retention period | Owner | Before production launch approval | Open |
| Purge-audit retention period | Owner and operations lead | Before production launch approval | Open |
| Restricted audit access owners | Operations lead | Before production launch approval | Open |
