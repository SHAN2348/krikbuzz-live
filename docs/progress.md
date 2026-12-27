# Progress

Current phase: complete (27 Dec 2026)
Branch: main | Last commit: see `git log --oneline`

## Cards
- [x] 00 Foundation      - [x] 01 Backend        - [x] 02 Database
- [x] 03 Auth            - [x] 04 Scoring        - [x] 05 Simulator
- [x] 06 WebSocket       - [x] 07 Predictions    - [x] 08 Chat
- [x] 09 AI commentary   - [x] 10 Ask AI         - [x] 11 Frontend
- [x] 12 Integration     - [x] 13 Contract tests - [x] 14 Performance
- [x] 15 Deployment      - [x] 16 Bonus (voice "Ask the match")
- [x] Innings summary    - [x] Two instances with Redis (checked locally)

Not built: push notifications for wickets, offline scorecard (PWA).

## Tests executed (27 Dec unless noted)
| Test | Result |
|---|---|
| pytest, local | 123 passed |
| ws_check on live, 50 fans | 10/10 balls to every fan, 2.50 s per ball, 117 ms spread, replay in order |
| two_instances_check, two local servers with shared Redis | PASS, 162 ms furthest apart, chat relayed once |
| Live innings summaries | source `ai` |
| Manual live checks: abusive chat blocked, unanswerable question refused, prediction scored, voice question | pass |

## Live deployment
Backend: https://krikbuzz-live-global.onrender.com
Frontend: https://krikbuzz-live-global.vercel.app
