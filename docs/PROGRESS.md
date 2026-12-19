# Progress

## Current phase: S3 Event lifecycle and registration services

- Migrating participant onboarding to authenticated accounts and numbered event seats. Domain fields, in-memory uniqueness, seat claiming, account-bound participant services, event seat-count changes, and logged-in participant API paths are underway; existing tests still need migration to the new contract.
- Migrated repository and service tests to B2 event-seat and participant-id signatures; `pytest tests/repositories tests/services` passes.
- Migrated API route tests to OTP bearer authentication, event seat claims, and event-scoped participant routes; full backend test suite passes.
- Rechecked API tests against the printed OpenAPI paths; full backend `pytest` run passes (98 tests).

## Done

- Backend skeleton runs with FastAPI health endpoint, environment settings, and a passing API test.
- Domain enums, dataclasses, and event state machine are implemented with transition tests.
- Pure Python engine foundations now validate inputs, expand restrictions, build eligibility sets, and independently verify assignments.
- Randomized augmenting-path matching, infeasibility explanations, and the assignment generation API are implemented with engine tests.
- Repository interface and in-memory storage now support version checks, participant lookups, restrictions, assignments, and audit entries.
- Event lifecycle, participant registration, and restriction services are implemented with service tests.
- Draw generation, idempotency, reveal, and participant assignment retrieval are implemented in the draw service.
- Minimum-change recovery now rebuilds valid assignments after withdrawals and reports kept, changed, and locked givers.
- Recovery service now handles participant withdrawals, organizer proposal review, atomic approval, and withdrawn assignment access.
- API plumbing now provides auth dependencies, service providers, structured exception responses, and CORS configuration.
- Organizer event routes now expose explicit response schemas, organizer authorization, invite tokens only at creation, and allowlisted participant/audit views.
- Participant routes now support token-authenticated profile, registration, self-restrictions, candidate lookup, withdrawal, assignment access, and gift delivery status/confirmation.
- Participant records and in-memory storage now retain courier details and support recipient assignment lookup for privacy-safe incoming status.
- User accounts now support unique normalized email and phone, passwordless email OTP signup/login, hashed single-use challenges and sessions, profile/avatar updates, and bearer-token organizer authorization.
- Event transitions save detached event copies, preventing version conflicts across consecutive state changes and preserving optimistic version checks.
- Notification layer now provides privacy-conscious plain-text templates, a console sender with an in-memory outbox, and configurable local app URL.
- Participant, draw, and recovery actions now send best-effort email notifications; reminder windows are tracked per invitee and an X-Job-Secret protected tick endpoint closes due events and sends reminders.

## Next

- Build frontend organizer and participant flows on top of the local API.

## Frontend

- Added a React Router foundation with landing, organizer, event, invitation, and participant routes; API client and typed endpoint wrappers; and shared layout/status/loading/error components.
- Organizer screens now support stub ID login, event listing and creation, lifecycle actions, invitations, participant and restriction management, recovery review, and audit history. Production frontend build passes.
- Participant `/me` now shows event and registration status, editable registration details, self restrictions, withdrawal confirmation, a click-to-reveal assignment, gift tracking, and privacy-safe incoming gift confirmation. Production frontend build passes.
- Frontend now uses a shared tokenized visual system with responsive form, button, card, badge, alert, table, stats, invite-copy, and page-header primitives; all existing routes retain their behavior. Date, audit, and budget displays use consistent formatting. Production frontend build passes.
- Event room now renders the themed seat scene with live seat polling, keyboard-accessible seat panels, invite links, registration progress, organizer lifecycle controls, keep-apart strings, and participant profile/delivery forms through the draw. Production frontend build passes.

## Notes

-

- Recovery proposal storage supports atomic versioned commits and preserves prior assignment versions.

- Rewrote the local HTTP demo seeder for six OTP-authenticated accounts with avatars, Asha as organizer, a six-seat couch room, completed registrations, and the mutual Asha-Ben restriction; it prints all emails and the event id while leaving registration open. Frontend polish adds route titles, shared control and focus styling, 390px layout refinements, and reduced-motion overrides. Production frontend build passes.
