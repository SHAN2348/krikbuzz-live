# API contract
Source: official problem statement. "Our choice" items are not specified there.

| Method | Path | Auth | Request | Response |
|---|---|---|---|---|
| GET | /api/health | none | - | {"status":"ok"} |
| POST | /api/auth/signup | none | {email,password,name} | {token,user} |
| POST | /api/auth/login | none | {email,password} | {token,user} |
| GET | /api/matches | our choice: none | - | shape not specified |
| GET | /api/matches/:id/balls?since=<seq> | our choice: none | - | {"balls":[...]} every ball after seq |
| POST | /api/matches/:id/predictions | Bearer (fan) | {innings,over,bucket} bucket 0-5, 6-10, 11+ | not specified |
| GET | /api/matches/:id/leaderboard | our choice: none | - | not specified |
| POST | /api/matches/:id/chat | Bearer | {text} | not specified; 422 if abusive |
| POST | /api/matches/:id/ask | our choice: none | {question} | {"answer":"..."} |
| POST | /api/matches/:id/simulate | admin only | not specified | not specified |

## WebSocket
`/ws?matchId=<id>&since=<seq>`
Every ball: JSON with "type":"ball" and an increasing integer "seq".
Our choice: "commentary" messages carry the ball's seq as "ball_seq"; "chat" messages have no seq.

## Our choices for errors
401 missing/invalid token, 403 wrong role, 409 duplicate prediction or locked over,
422 validation or abusive chat, 429 chat rate limit (5 messages per 10 s).
