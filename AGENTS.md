# AGENTS.md - rules for every coding session

## Start of session
Read AGENTS.md, docs/project.md, docs/progress.md, docs/architecture.md.
Inspect the code, run `git status`, resume the last verified task.
The repository is the truth. Never regenerate working code.

## Workflow
- One card at a time. Explain, implement, test, review, commit, then wait for approval.
- Developer uses Windows, VS Code, PowerShell. Open new files with `code <path>`.
- Never claim something works without running it.
- No push to GitHub without the developer's approval.

## Architecture rules
- The database is the source of truth. Persist a ball before publishing it.
- `seq` is unique per match and only increases.
- Routes stay thin: business logic in services, scoring in pure functions.
- The simulator and the WebSocket broadcaster never wait for AI or a slow client.
- One Uvicorn worker (in-memory connection manager and a single simulator).

## Security rules
- No secrets in code or Git. Secrets come from environment variables.
- Hash passwords with Argon2. Check roles on the server. Validate all input.
- AI keys never reach the frontend.

## Testing
Every business rule gets a test. See docs/testing.md.

## End of session
Run tests, check `git status`, update docs/progress.md (commit hash, next task, bugs).
