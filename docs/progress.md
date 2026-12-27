# Progress

Current phase: Fix round A - AI gaps and innings summary G2 (awaiting verification)
Branch: main | Last commit: see `git log --oneline`

## Cards
- [x] 00 Foundation      - [x] 01 Backend        - [x] 02 Database
- [x] 03 Auth            - [x] 04 Scoring        - [x] 05 Simulator
- [x] 06 WebSocket       - [x] 07 Predictions    - [x] 08 Chat
- [x] 09 AI commentary   - [x] 10 Ask AI         - [x] 11 Frontend
- [x] 12 Integration     - [ ] 13 Contract tests - [ ] 14 Performance
- [ ] 15 Deployment      - [ ] 16 Bonus

## Revised schedule (IST) - behind the original plan
- [ ] 26 Dec night: 02, 03
- [ ] 27 Dec 07:00-12:00: 04, 05, 06 + backend deployed
- [ ] 27 Dec 12:00-16:00: 07, 08, 09, 10
- [ ] 27 Dec 16:00-19:30: 11, 12
- [ ] 27 Dec 19:30-22:00: 13, 14, 15, submit (buffer until 23:59)
Deferred: bonus (only if time remains), Redis scaling, innings summary.

## Tests executed
| Date | Card | Test | Result |
|---|---|---|---|
| 26 Dec | 01 | pytest (3), Neon check, health on Windows | pass |
| 26 Dec | 03 | auth and role tests (11 total) | pass |
| 26 Dec | 02 | migration on Neon, pytest (6), alembic check | pass |
| 27 Dec | 14 | ws_check on live: 50 fans, 10/10 balls, 25 ms spread, clean replay | pass |
| 27 Dec | 10 | pytest (98) on Neon; ask verified on the live link | pass |
| 27 Dec | 09 | pytest (78) on Neon; AI commentary seen on the live link | pass |
| 27 Dec | 08 | pytest (58) on Neon, real Groq ALLOW/BLOCK | pass |

## Live deployment
https://krikbuzz-live-global.onrender.com
Frontend: https://krikbuzz-live-global.vercel.app
26 Dec: ws_check with 50 fans passed (2.50 s per ball, 54 ms spread, clean replay).

## Exact next task
Migrate (0003), make phrases, push. Then G1 Redis, then PWA and wicket notifications, then submit.
