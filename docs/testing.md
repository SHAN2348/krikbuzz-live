# Testing
- Unit (pytest): scoring, extras, over completion, prediction points (10/3/0).
- Integration: auth, roles, prediction locking, duplicate submission, chat rate limit.
- Contract: every endpoint against the problem statement.
- WebSocket: multiple clients, disconnect, reconnect with since, no gaps/duplicates, replay under live load.
- Load: 50 clients, measure publish-to-receive latency.
- Manual: phone layout, keyboard navigation, AI provider switched off.

## Results log
| Date | Card | Test | Result |
|---|---|---|---|
| 26 Dec | 06 | 50 WebSocket clients on the live server, reconnect replay | pass (54 ms spread) |
| 27 Dec | 08 | chat tests (58 total), real Groq moderation | pass |
| 27 Dec | 09 | commentary tests (78 total), seen on the live server | pass |
| 27 Dec | 10 | ask tests (98 total), live question | pass |
| 27 Dec | 11/12 | Vercel app against live API; phone check by developer | pass, nothing broke |
| 27 Dec | 13 | API contract tests (109 total, local PostgreSQL) | pass |
