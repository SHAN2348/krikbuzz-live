# Development plan

| Card | Module | Pri | Needs | Acceptance |
|---|---|---|---|---|
| 00 | Foundation | P0 | - | docs exist, .env ignored, first commit |
| 01 | Backend base | P0 | 00 | server starts, DB connects, health works |
| 02 | Database | P0 | 01 | migrations apply, constraints tested |
| 03 | Auth and roles | P0 | 02 | fans blocked from admin, bad logins rejected |
| 04 | Scoring | P0 | 02 | scoreboard matches delivery history |
| 05 | Simulator | P0 | 04 | ball every <=3 s, no duplicate seq after restart |
| 06 | WebSocket | P0 | 05 | replay with no gaps/duplicates, <1 s |
| 07 | Predictions | P0 | 03, 05 | locking and scoring tests pass |
| 08 | Chat | P0 | 03, 06 | rate limit, 422, live delivery |
| 09 | AI commentary | P0 | 06 | every ball has a result or failure state, no delay |
| 10 | Ask the Match | P0 | 04 | grounded answers, refusals tested |
| 11 | Frontend base | P0 | - | all screens, mobile-first |
| 12 | Integration | P0 | 06-11 | real backend, no mocks |
| 13 | Contract tests | P0 | 12 | every endpoint matches statement |
| 14 | Performance | P0 | 13 | 50 clients measured |
| 15 | Deployment | P0 | 14 | public URL verified on phone |
| 16 | Bonus | P2/P3 | all | only if all P0 pass |
