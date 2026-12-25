# API contract
Source of truth: the official problem statement. Items marked TBD must be copied from it. Do not guess.

| Method | Path | Auth | Request | Response |
|---|---|---|---|---|
| GET | /api/health | none | - | TBD |
| POST | /api/auth/signup | none | TBD | TBD |
| POST | /api/auth/login | none | TBD | TBD |
| GET | match retrieval (path TBD) | TBD | - | TBD |
| GET | ball history (path TBD) | TBD | - | TBD |
| POST | /api/matches/:id/predictions | fan | {innings, over, bucket: "0-5" or "6-10" or "11+"} | TBD |
| GET | /api/matches/:id/leaderboard | TBD | - | TBD |
| POST | /api/matches/:id/chat | fan | TBD | TBD (422 abusive) |
| POST | /api/matches/:id/ask | TBD | {question} | {answer} |
| POST | admin simulation (path TBD) | admin | TBD | TBD |

WebSocket: `/ws?matchId=demo&since=0`, JSON messages with integer `seq`. Message shape: TBD.
Errors: rate limit (chat: 5 messages / 10 s per fan), auth, validation - formats TBD.
