# Progress

Current phase: CARD 04 - Cricket scoring (awaiting verification)
Branch: main | Last commit: see `git log --oneline`

## Cards
- [x] 00 Foundation      - [x] 01 Backend        - [x] 02 Database
- [x] 03 Auth            - [ ] 04 Scoring        - [ ] 05 Simulator
- [ ] 06 WebSocket       - [ ] 07 Predictions    - [ ] 08 Chat
- [ ] 09 AI commentary   - [ ] 10 Ask AI         - [ ] 11 Frontend
- [ ] 12 Integration     - [ ] 13 Contract tests - [ ] 14 Performance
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

## Exact next task
Apply migration 0002, run tests, seed demo, commit CARD 04. Then CARD 05 (simulator).
Open: decide how many old demo loops to keep (storage and size of since=0).
