# API contract
Source: official problem statement. "Our choice" items are not specified there.

| Method | Path | Auth | Request | Response |
|---|---|---|---|---|
| GET | /api/health | none | - | {"status":"ok"} |
| POST | /api/auth/signup | none | {email,password,name} | {token,user} |
| POST | /api/auth/login | none | {email,password} | {token,user} |
| GET | /api/matches | our choice: none | - | our choice: {"matches":[summary]}; extra GET /api/matches/:id returns one summary |
| GET | /api/matches/:id/balls?since=<seq> | our choice: none | - | {"balls":[...]} every ball after seq |
| POST | /api/matches/:id/predictions | Bearer (fan) | {innings,over,bucket} bucket 0-5, 6-10, 11+ | not specified |
| GET | /api/matches/:id/leaderboard | our choice: none | - | not specified |
| POST | /api/matches/:id/chat | Bearer | {text} | not specified; 422 if abusive |
| POST | /api/matches/:id/ask | our choice: none | {question} | {"answer":"..."} |
| POST | /api/matches/:id/simulate | admin only | our choice: optional {"balls":1..36} | {"balls":[...]} |

## WebSocket
`/ws?matchId=<id>&since=<seq>`
Every ball: JSON with "type":"ball" and an increasing integer "seq".
Our choice: "commentary" messages carry the ball's seq as "ballSeq"; "chat" messages have no seq.

Commentary arrives after its ball:
{"type":"commentary","matchId","ballSeq","text","source"} where source is "ai" or "template".
Ball objects also carry `commentary` and `commentarySource` (both null until written).
A client that reconnects should refetch /balls?since=<oldest ball without commentary, minus 1>.

## Our choices for errors
401 missing/invalid token, 403 wrong role, 409 duplicate prediction or locked over,
422 validation or abusive chat, 429 chat rate limit (5 messages per 10 s).

## Ball message (REST and WebSocket)
type, seq, matchId, cycle, innings, battingTeam, over, ball, batter, nonStriker, bowler,
runs, runsBat, extraRuns, extraType, wicket, dismissal, playerOut, commentary,
score {runs, wickets, overs, runRate}. `over` is 1-based; wides and no-balls repeat the ball number.

Ball history is kept for the last 2 demo loops (SIM_KEEP_CYCLES). `seq` never restarts.
No `since` on /ws: live balls only. Close codes: 1008 unknown match, 1013 too slow.

## Predictions
POST returns {id, innings, over, bucket, cycle}. 409 if locked or already predicted.
An over is locked from its first delivery. An over cut short by the innings ending is scored.
GET leaderboard: {"leaderboard":[{rank,userId,name,points,exact,scored}]} (all demo loops).
Extra: GET /api/matches/:id/predictions/me (current loop).

## Chat
POST returns {type,id,matchId,userId,name,text,createdAt,moderation}. 422 blocked, 429 over the limit.
The same object (without moderation) is sent on /ws with "type":"chat" and no seq.
Extra: GET /api/matches/:id/chat?limit=50 -> {"messages":[...]}.

## Ask the match
POST /api/matches/:id/ask {question (1-300 chars)} -> {"answer", "answerable", "understoodBy"}.
No login needed; 10 questions per 10 s per address (429). Answers cover the current match only.
The server computes every name and number; the AI only picks which fact a free-form
question is about. Questions the data cannot answer get a fixed refusal (answerable false).

## Innings summaries
GET /api/matches/:id/summaries -> {"summaries":[{cycle,innings,battingTeam,runs,wickets,
highlights:[3 strings],source:"ai"|"template"}]}, newest first.
Commentary `source` can be "ai" (written for this ball), "bank" (written by the AI earlier)
or "template".
