# Secret Santa, Sorted — Agent Rules

## Project
Secret Santa event platform (AWS hackathon). Full spec: docs/PROJECT_SPEC.md. Decisions: docs/DECISIONS.md. Progress: docs/PROGRESS.md.

## Stack
- Backend: Python 3.11, FastAPI, pytest. Frontend: React + Vite (later).
- Local first. AWS (DynamoDB, Lambda, Cognito, SES, EventBridge, Amplify) comes after local works.

## Architecture rules
- backend/app/engine/ is pure Python. No imports from AWS, DB, FastAPI.
- All storage goes through backend/app/repositories/ interfaces. In-memory implementation first.
- All email goes through backend/app/notifications/ interface. Console sender first.
- Config via environment variables only. No hardcoded secrets.
- Backend authorizes every request. Never rely on frontend hiding data.
- Assignments are never returned by participant-list endpoints.
- Event state changes must follow the state machine in domain/.

## Working rules
- Do one task at a time. Touch only files named in the task.
- Do not scan the whole repo. Read only what is needed.
- Write pytest tests for every new logic.
- Run tests before finishing. Do not finish with failing tests.
- No new dependencies without saying so.
- No extra features beyond the task.
- Keep code simple, typed, short functions.
- Reply with: changes made + max 3-line summary. No long explanations.
- At the end, update docs/PROGRESS.md.