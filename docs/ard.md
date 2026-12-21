# Architecture Requirements Document (ARD)

## Document Metadata

- **Product/Application:** Private To-Do List
- **Version:** 1.0

---

## 1. Architecture Summary

**FEAT-001 — Private To-Do List With Login** is the single feature. A responsive React frontend and FastAPI backend run on managed hosting behind one HTTPS origin. FastAPI checks the managed identity provider’s session on each task request and scopes all task access to the authenticated account in managed PostgreSQL. The launch team grants and revokes access in the provider’s admin console, outside the app. One feature specification retains the approved five implementation tasks.

## 2. Architecture Drivers

- PRD-FR-001 — Invited users sign in with a single-use email link and can request a fresh link without contacting the launch team.
- PRD-FR-002 — Signed-in users can add, view, rename, complete, reopen, and delete persistent tasks in desktop and mobile browsers.
- PRD-NFR-001 — Only the authenticated task owner can read or change their tasks. The business owner has no privileged access to staff lists.
- CON-001 — Deliver one feature, one specification, and five implementation tasks.
- CON-002 — Support desktop and mobile browsers; initial invitations remain outside the app.
- CON-003 — No fixed deadline, budget cap, required vendor or platform, or special compliance requirement has been identified.
- KPI-001 — The business measures missed deadlines in a separate tally; the app does not collect due dates or calculate the KPI.

## 3. Architecture Principles

1. Enforce privacy on the server for every task operation; never rely on browser state for authorization.
2. Delegate identity, email delivery, hosting, and database recovery to managed services; keep the app responsible for task behavior and ownership.
3. Reuse established repository and platform patterns where appropriate.
4. Keep presentation, orchestration, domain, integration, and persistence concerns separated.

## 4. System Context

### 4.1 Actors

- **Business owner and staff** — Sign in from desktop or mobile browsers and manage only their own lists.
- **Launch team** — Provisions, invites, and disables accounts outside the app; runs restricted purges; responds to delivery issues and platform alerts.
- **Business owner as measurement lead** — Coordinates the separate before-and-after tally. No integration with the app is required.

### 4.2 External Systems

| ID | System | Purpose | Interface | Owner |
|---|---|---|---|---|
| EXT-001 | Managed application hosting | Hosts React and FastAPI, routes traffic, and supplies built-in monitoring | HTTPS ingress, managed routing, monitoring console | Hosting provider operates; launch team configures and responds |
| EXT-002 | Managed identity provider with built-in email delivery | Provisions invited accounts, issues and validates links, manages and verifies sessions, and records sign-in and admin activity | Admin console, HTTPS browser and server interfaces, email | Identity provider operates; launch team administers accounts and handles persistent delivery issues |
| EXT-003 | Managed PostgreSQL | Stores tasks and purge audit records; provides backups and point-in-time recovery | PostgreSQL over TLS, managed recovery console | Database provider operates; launch team configures recovery and verifies restores |

## 5. Technology Stack

| Layer | Technology | Version/Constraint | Rationale |
|---|---|---|---|
| Frontend | React | Use the repository-supported React stack | Standard frontend technology stack for generated applications. |
| Backend | FastAPI | Use the repository-supported FastAPI stack | Standard backend API technology stack for generated applications. |
| Data | Managed PostgreSQL | Supported major version TBD (ARC-OQ-001); point-in-time recovery required | Durable relational storage with managed recovery. |
| Hosting | Managed application hosting | Provider and plan TBD (ARC-OQ-001); one HTTPS origin per hosted environment, with `/api` routed to FastAPI | Supports desktop and mobile browser access without requiring separate frontend and API origins. |
| Identity and email | Managed identity provider | Provider and plan TBD (ARC-OQ-001); invitation-only email links, built-in email delivery, and live session verification required | Keeps link issuance, delivery, and session lifecycle with the identity provider. |

## 6. Logical Architecture

### 6.1 Components

#### COMP-001 — React Web Client

- **Responsibility:** Render the sign-in and responsive task-list views.
- **Inputs:** User actions, callback outcomes, and task API responses.
- **Outputs:** Fresh-link requests and task requests; user-facing success and error states.
- **Dependencies:** COMP-002 and EXT-001.
- **Repository Area:** `TBD` (ARC-OQ-002).

#### COMP-002 — FastAPI Application

- **Responsibility:** Integrate with managed identity, verify sessions, validate task requests, enforce ownership, and apply task changes.
- **Inputs:** Link requests, identity callbacks, session cookies, and task requests.
- **Outputs:** Sign-in results, owner-scoped task responses, and privacy-safe operational signals.
- **Dependencies:** EXT-002 and COMP-003.
- **Repository Area:** `TBD` (ARC-OQ-002).

#### COMP-003 — Persistence Layer

- **Responsibility:** Persist task state and purge audit records and execute owner-scoped task queries.
- **Inputs:** Verified account identifiers, validated task changes, and restricted purge operations.
- **Outputs:** Task results, persistence outcomes, and purge audit records.
- **Dependencies:** EXT-003.
- **Repository Area:** `TBD` (ARC-OQ-002).

#### COMP-004 — Restricted Offboarding Command

- **Responsibility:** Purge a disabled account’s tasks after its approved recovery window and record the outcome without exposing task content.
- **Inputs:** Authorized operator, target account identifier, and checklist evidence of eligibility.
- **Outputs:** Purge result and content-free audit record.
- **Dependencies:** COMP-003, EXT-002, and the launch team’s offboarding checklist.
- **Repository Area:** `TBD` (ARC-OQ-002).

### 6.2 Data Flow

1. The launch team provisions invited users and sends initial invitations from the identity provider’s console. The provider delivers the links through its built-in email service.
2. When a user opens a valid link, the provider validates it and establishes a managed session through the FastAPI integration. The browser receives a secure, HTTP-only session cookie and opens the private list. Expired or used links do not create a session; the sign-in page can request a replacement for an invited account.
3. React sends same-origin task requests under `/api`. FastAPI verifies that the provider-managed session is active, derives the account identifier from the verified identity, and sends an owner-scoped operation to PostgreSQL. It returns only that account’s data.
4. On departure, the launch team disables the account in the provider console. FastAPI denies subsequent task requests for that account. After the recovery window, the launch team verifies that the account is still disabled and runs the restricted purge command.

## 7. Architecture Decisions

### ARD-DEC-001 — Managed Hosting With One Public Origin

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001, CON-002

**Decision**

Use managed hosting for React and FastAPI. Serve the browser app and route `/api` on the same HTTPS origin. Use local development, hosted staging with test accounts, and production.

**Rationale**

A single origin simplifies browser session handling. Managed hosting reduces the infrastructure the launch team operates, and staging provides a separate place to verify sign-in and account isolation.

**Consequences**

- Hosting selection must support both workloads and same-origin path routing.
- Staging and production must use separate identity and data resources.

**Alternatives Considered**

- A self-operated cloud VM or company-hosted infrastructure adds infrastructure operations.
- Separate frontend and API domains add cross-origin configuration.
- Local development plus production alone omits a hosted prelaunch integration environment.

### ARD-DEC-002 — Managed PostgreSQL With Point-in-Time Recovery

- **Status:** Accepted
- **Related Requirements:** PRD-FR-002, PRD-NFR-001

**Decision**

Use managed PostgreSQL as the task system of record. Enable managed point-in-time recovery and verify a restore in staging.

**Rationale**

PostgreSQL supports durable task storage and owner-scoped operations. Managed recovery allows testing a restore to a chosen point instead of relying only on snapshots.

**Consequences**

- Restore procedures must avoid reintroducing access to purged or disabled accounts’ data.

**Alternatives Considered**

- Self-operated PostgreSQL or SQLite on a persistent volume transfers more database and recovery work to the launch team.
- Snapshot-only backups offer fewer recovery points.

### ARD-DEC-003 — Provider-Managed Invitation, Email, and Sessions

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-NFR-001

**Decision**

Use a managed identity provider with built-in email delivery for initial and replacement links. The launch team provisions and disables accounts in the provider console. Use a secure, HTTP-only session cookie and check the provider-managed session on every task request. Use the provider’s documented link and session expiration defaults after verifying them in staging.

**Rationale**

Delegating identity avoids maintaining custom link and session infrastructure. Live checks enforce account disablement without waiting for an independently validated browser token to expire.

**Consequences**

- Provider availability and verification latency affect task requests. FastAPI denies task access if active identity cannot be verified.
- Provider selection must confirm that disabling an account causes checks of its existing sessions to fail.

**Alternatives Considered**

- App-managed links and sessions increase custom security and delivery work.
- A separate transactional email service adds another integration.
- Local validation of short-lived browser tokens does not directly check current account status on each request.
- Administrative scripts and explicit expiration overrides are unnecessary if the console and provider defaults meet the verified needs.

### ARD-DEC-004 — Recoverable Offboarding With a Restricted Manual Purge

- **Status:** Accepted
- **Related Requirements:** PRD-NFR-001

**Decision**

Keep a disabled account’s tasks inaccessible during an agreed recovery window, then purge them using a restricted command and offboarding checklist. Retain the provider’s sign-in and administration records and an app record of the purge, excluding task content.

**Rationale**

A recovery window allows the launch team to correct an accidental disablement. A restricted manual command keeps final deletion under the launch team’s control without adding an in-app administration feature.

**Consequences**

- The launch team tracks eligibility, verifies that the account is still disabled, and runs the purge when due.
- Backup expiration and restore handling must be defined separately from deletion in the live database.

**Alternatives Considered**

- Immediate purge removes the recovery window; indefinite retention provides no routine deletion point.
- An automated scheduled job adds background operations.
- Per-task change auditing collects more private activity metadata than the agreed audit scope.

### ARD-DEC-005 — Built-In Monitoring and Measured Launch Readiness

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001

**Decision**

Use managed platform monitoring and alerts, with the launch team responding. Agree on concurrent usage, task-response latency, uptime, recovery time, and recovery-point targets before launch; validate them through staging tests and production monitoring.

**Rationale**

App-level measurements capture the combined effect of hosting, identity checks, and database access without requiring a separate monitoring service.

**Consequences**

- Quantitative targets and alert conditions must be agreed and documented before launch.

**Alternatives Considered**

- Provider availability commitments and smoke tests do not establish app-level latency or recovery performance.
- Separate monitoring adds an operator-managed integration.

## 8. API and Integration Architecture

The app endpoint contracts below are proposed implementation designs (assumption). Confirm route names and provider-specific details under ARC-OQ-005.

### ARD-API-001 — Personal Task API

- **Type:** REST
- **Operation/Topic:** `GET /api/tasks`, `POST /api/tasks`, `PATCH /api/tasks/{task_id}`, `DELETE /api/tasks/{task_id}`
- **Provider:** COMP-002.
- **Consumers:** COMP-001.
- **Authentication:** Secure, HTTP-only session cookie; live provider session verification and server-side task ownership checks.
- **Versioning:** Internal same-origin API coordinated with the React client; no public compatibility commitment (assumption).

**Request/Input Contract**

Create accepts a title and defaults to `open`. Update accepts a title, a status of `open` or `completed`, or both. Update and delete take a task identifier in the path. The server derives ownership from the verified session and does not accept an owner identifier from the client.

**Response/Output Contract**

List returns only the authenticated account’s tasks. Create and update return the saved task identifier, title, and status. Successful delete returns no task content.

**Error Handling**

Reject invalid input and unauthorized requests. Return the same not-found response for an absent task and a task belonging to another account. Return a generic temporary error if session verification or persistence is unavailable; do not disclose task data. Reads are safe to retry. Do not automatically retry create after an ambiguous failure; refresh the list to reconcile. Updates set the requested values rather than toggling state, and a repeated delete must not affect other tasks.

### ARD-API-002 — Email-Link and Session Integration

- **Type:** REST
- **Operation/Topic:** `POST /api/auth/link`, `GET /api/auth/callback`, and provider HTTPS operations for link delivery, verification, and live session checks; exact provider endpoints TBD (ARC-OQ-005).
- **Provider:** COMP-002 for app endpoints; EXT-002 for managed identity operations.
- **Consumers:** COMP-001, the user’s browser, and COMP-002 for server-to-provider checks.
- **Authentication:** Link requests accept an email address before sign-in. Callbacks require valid single-use provider proof. Server-to-provider calls use protected provider credentials as applicable.
- **Versioning:** Use the provider’s supported interface version, TBD (ARC-OQ-005); coordinate app endpoint changes with React (assumption).

**Request/Input Contract**

A fresh-link request submits an email address. The callback receives provider-issued proof. On task requests, FastAPI verifies the cookie’s associated managed session and obtains the stable provider account identifier.

**Response/Output Contract**

Link requests return a generic acknowledgement that does not reveal invitation status. Valid callbacks establish the cookie and redirect to the list. Session checks return verified account identity or deny access.

**Error Handling**

Expired, used, and invalid links do not establish a session. Let invited users request a fresh link; never provision an uninvited account through this flow. Apply rate limits to replacement requests. Do not replay a consumed callback or automatically resend links. Fail closed if the provider cannot verify the session.

## 9. Data Architecture

### DATA-001 — Private Task

- **Purpose:** Store a task identifier, owner account identifier, title, and open or completed status.
- **System of Record:** Managed PostgreSQL (EXT-003).
- **Classification:** Confidential (assumption; ARC-OQ-006).
- **Retention:** Keep live tasks until user deletion or an eligible offboarding purge. Keep disabled users’ lists inaccessible during the recovery window. Window duration and backup retention are TBD (ARC-OQ-004).
- **Key Relationships:** Each task belongs to exactly one DATA-002 account; each account has one logical list, which may be empty.

### DATA-002 — Invited Account and Session

- **Purpose:** Identify the invited user and establish whether access is active.
- **System of Record:** Managed identity provider (EXT-002). PostgreSQL uses the stable provider account identifier to link tasks to their owner.
- **Classification:** Restricted (assumption; ARC-OQ-006).
- **Retention:** Use verified provider defaults for link and session lifetimes. Disabled account-record and identity audit retention are TBD (ARC-OQ-004).
- **Key Relationships:** The same ownership rules apply to business owner and staff identities. A disabled account cannot access DATA-001.

### DATA-003 — Offboarding Purge Audit Record

- **Purpose:** Record the operator, target account identifier, time, and purge outcome without task content.
- **System of Record:** Managed PostgreSQL (EXT-003), separate from provider sign-in and administration records.
- **Classification:** Restricted (assumption; ARC-OQ-006).
- **Retention:** TBD (ARC-OQ-004).
- **Key Relationships:** References DATA-002 by stable account identifier and remains separate from deleted DATA-001 rows.

### Data Migration

- **Required:** No.
- **Approach:** Users manually copy the open tasks they still need from their notes and messages. No automated import or KPI tally integration is in scope.

## 10. Security Architecture

### ARD-SEC-001 — Invitation-Only Access and Task Isolation

- **Related Requirements:** PRD-FR-001, PRD-NFR-001

The implementation must:

- Verify the provider-managed session on every task request and deny access if the session is inactive, the account is disabled, or verification is unavailable.
- Scope task reads and mutations, including direct requests by task ID, to the verified account. Derive the owner identifier on the server.
- Protect cookie-authenticated mutations against cross-site request forgery. Use HTTPS and cookies with `Secure`, `HttpOnly`, and an appropriate `SameSite` policy verified with the provider callback flow.
- Restrict provisioning, disablement, and offboarding purges to approved launch team operators. Verify purge eligibility before removing tasks and record the outcome without task content.

The implementation must not:

- Offer public sign-up or password login, or allow a business owner or staff account to view or change anyone else’s tasks.
- Disclose task data on denied requests, reveal whether an email address is invited in a link-request response, or log task content, sign-in links, tokens, or cookies.

### Security Controls

- **Authentication:** Managed single-use email links, provider defaults verified in staging, and active session checks on each task request. Confirm provider-specific cookie and callback settings under ARC-OQ-005.
- **Authorization:** Server-enforced ownership for all task operations. Separate operator permissions for account administration and the restricted purge command.
- **Secrets Management:** Store credentials in managed environment secret facilities, separate by environment, and restrict access to the services and operators that need them.
- **Encryption:** Use TLS for browser, identity, and database connections, and managed encryption at rest for data stores and backups.
- **Audit Logging:** Retain provider sign-in and account administration records and content-free purge records. Restrict audit access to authorized launch team operators. No special compliance requirement has been identified.
- **Dependency/CVE Scanning:** Enforced by BuildIQ's build checks.
- **SBOM:** Not in scope for now.

## 11. Reliability, Performance, and Scalability

### ARD-OPS-001 — Concurrent Usage and Task-Response Latency

- **Target:** Support the agreed number of concurrent signed-in users while keeping the agreed task-response percentile at or below the latency threshold. Concurrency, percentile, threshold, and workload mix are TBD (ARC-OQ-003).
- **Validation Method:** Run a staging load test covering task reads and mutations, including live provider session verification. Compare measured latency at the agreed concurrency with the target and monitor production latency after launch.

### ARD-OPS-002 — Availability

- **Target:** Meet an agreed percentage of successful availability checks over a defined measurement window. Percentage, window, and probe scope are TBD (ARC-OQ-003).
- **Validation Method:** Verify uptime probes and alert delivery in staging; compare production monitoring results against the target over the agreed window.

### ARD-OPS-003 — Database Recovery

- **Target:** Restore within the agreed recovery time objective and with no more data loss than the agreed recovery point objective. Both values are TBD (ARC-OQ-003).
- **Validation Method:** Run a staging point-in-time restore using test data. Measure elapsed time until the app can use the restored database and the gap between the simulated incident and the latest recovered write. Verify that disabled accounts remain inaccessible and purged records are not returned to active use.

## 12. Observability

- **Logging:** Use built-in platform logs for service errors and request outcomes. Review sign-in and account administration events in the provider console and purge outcomes in the restricted audit store.
- **Metrics:** Monitor uptime, task-response latency, service errors, and identity and database health where exposed by the platforms.
- **Tracing:** Use request correlation identifiers in app logs and built-in tracing where available (assumption; ARC-OQ-007). No separate tracing service is planned.
- **Alerting:** Use built-in alerts. The launch team responds to uptime, latency, and service error alerts; alert thresholds and response ownership are TBD (ARC-OQ-003 and ARC-OQ-007).
- **Sensitive Data Restrictions:** Exclude task titles, request bodies containing task content, sign-in links, credentials, cookies, and raw email addresses from general telemetry. Restrict access to provider audit records and purge metadata.

## 13. Deployment Architecture

- **Environments:** Local development with test resources, separate hosted staging with test accounts and data, and production with separate resources for invited users.
- **Deployment Model:** Managed React and FastAPI workloads behind one HTTPS origin per hosted environment. Route `/api` to FastAPI, use separate database and identity resources for staging and production, and restrict the purge command to authorized operators outside public routes.
- **Configuration Management:** Use environment-specific settings and managed secret facilities for origins, callback URLs, credentials, and database connections. Use provider expiration defaults after staging verification.
- **Rollback:** Not in scope for now.
- **Infrastructure as Code:** Not in scope for now.

## 14. Testing Architecture

Required test levels:

- Unit tests — Verify task validation, status changes, ownership rules, and purge eligibility.
- Integration tests — Verify real provider session checks and documented expiration defaults in staging, including denial of existing sessions after disablement. Verify PostgreSQL persistence, purge behavior, and content-free audit records.
- Contract tests — Verify task request and response shapes, identity callback behavior, and consistent error responses.
- End-to-end tests — Verify invitation and replacement-link flows, rejection of expired and used links, and all task actions on desktop and mobile browsers. Verify persistence after refresh and that deleted tasks do not reappear.
- Security tests — Verify signed-out and uninvited denial, bidirectional isolation between owner and staff test accounts, mutation protection, and denial of task access when identity verification is unavailable. Confirm denied operations disclose no task data and leave tasks unchanged.
- Performance tests, where applicable — Exercise the agreed concurrent workload in staging and measure latency with live session verification. Exercise point-in-time recovery and validate against the agreed recovery targets.

Minimum quality expectations:

- **Coverage Threshold:** Enforced by BuildIQ's build checks.
- **Blocking Security Severity:** Enforced by BuildIQ's build checks.
- **Required Build/Lint Checks:** Enforced by BuildIQ's build checks.

## 15. Architecture Constraints

- ARC-CON-001 — The implementation must follow the mandated technology stack in Section 5: React for the frontend and FastAPI for the backend.
- ARC-CON-002 — Deliver one feature, one specification, and five implementation tasks. Invite the business owner and all intended staff at launch. Support desktop and mobile browsers; initial invitations and account administration remain outside the app.
- ARC-CON-003 — Each account has one private list. No shared lists, task assignment, privileged owner access, public sign-up, password login, or native apps.
- ARC-CON-004 — No fixed deadline, budget cap, required vendor or platform, or special compliance requirement has been identified. The architecture follows the managed-service choices in Section 7.
- ARC-CON-005 — No automated task import, due dates, reminders, or in-app missed-task reporting. Existing tasks are copied manually, and the business maintains its separate tally.

## 16. Risks and Trade-offs

| ID | Risk/Trade-off | Impact | Mitigation |
|---|---|---|---|
| ARC-RISK-001 | Live identity checks add a dependency to every task request | Provider outages can make lists unavailable; provider latency increases task-response times | Fail closed, include provider checks in staging load tests, and alert on task latency and service errors. |
| ARC-RISK-002 | Sign-in email is delayed, filtered, or limited by the provider plan | Invited users cannot sign in | Verify invitation and replacement delivery before launch. Include fresh-link instructions and assign a launch team contact for persistent failures. |
| ARC-RISK-003 | Manual offboarding purges can be late or target the wrong account | Data is retained too long or removed incorrectly | Use a restricted command and checklist to verify account identity, disabled status, and recovery-window expiry before purging. Record the outcome. |
| ARC-RISK-004 | A point-in-time restore can bring back previously purged rows | Data expected to be deleted can return to the live store | Restore into an isolated environment, reconcile restores against offboarding records, and verify access and purge state before putting recovered data into service. Define the reconciliation procedure under ARC-OQ-004. |

## 17. Open Architecture Questions

| ID | Question | Owner | Status | Decision/Due Date |
|---|---|---|---|---|
| ARC-OQ-001 | Which hosting and PostgreSQL providers and plans support the required routing, isolation, monitoring, and recovery features? Which PostgreSQL major version will be used? Which identity plan supports invitation-only links, built-in delivery, and live verification that rejects disabled accounts? | Launch team | Open | Before service provisioning and sign-in implementation |
| ARC-OQ-002 | Which repository paths house the frontend, API, persistence layer, and restricted offboarding command? | Implementation lead | Open | Before implementation |
| ARC-OQ-003 | What concurrent load, workload mix, latency percentile and threshold, availability percentage, probe scope and window, recovery time, and recovery point targets apply? | Launch team and business owner | Open | Before staging validation and launch |
| ARC-OQ-004 | How long are the offboarding recovery window, backup window, disabled-account record retention, provider audit retention, and app purge-audit retention? How will the launch team preserve the purge evidence needed to reconcile a restore and verify account eligibility before purge? | Launch team and business owner | Open | Before implementing offboarding and testing recovery |
| ARC-OQ-005 | What exact app and provider routes, API version, session-cookie and callback settings, link-request limits, and documented expiration values apply after provider selection? | Implementation lead and launch team | Open | Confirm integration settings before sign-in implementation; verify expiration and revocation behavior in staging before launch |
| ARC-OQ-006 | Do the proposed Confidential classification for tasks and Restricted classification for identity/session and purge audit records match the business’s data handling policy? | Business owner | Open | Before configuring production data controls |
| ARC-OQ-007 | What built-in tracing is available, and which launch team contacts receive alerts and handle persistent email delivery failures? | Launch team | Open | Before production rollout |

## 18. Feature Mapping

| Feature | Relevant Components | Decision IDs | Interface IDs | Security IDs |
|---|---|---|---|---|
| FEAT-001 | COMP-001, COMP-002, COMP-003, COMP-004 | ARD-DEC-001, ARD-DEC-002, ARD-DEC-003, ARD-DEC-004, ARD-DEC-005 | ARD-API-001, ARD-API-002 | ARD-SEC-001 |