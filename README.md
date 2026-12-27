# Krikbuzz Live
A real-time cricket match centre with AI, built for AccioJob India AI Open Round 2.

- **App:** https://krikbuzz-live-global.vercel.app
- **API:** https://krikbuzz-live-global.onrender.com/api/health

A demo match (`demo`, two fictional teams) plays in a loop, one ball every 2.5 s, while anyone
is using it. After 5 minutes with no visitor it pauses, so the free database can sleep, and it
resumes within seconds of the next request. The free server can take about a minute to wake.

## Test logins
Demo accounts for reviewers. They are not used anywhere else.

| Role | Email | Password |
|---|---|---|
| Fan | `demo.fan@example.com` | `KrikbuzzFan#2026` |
| Admin | `demo.admin@example.com` | `KrikbuzzDemoAdmin#2026` |

The only admin power is `POST /api/matches/demo/simulate` (bowl balls now).

## Feature status
| Requirement | Status |
|---|---|
| M1 Auth and roles | Done |
| M2 Live feed and scorecard | Done |
| M3 Realtime and replay | Done |
| M4 Predictions and leaderboard | Done |
| M5 Fan chat, rate limit, AI moderation | Done |
| M6 AI commentary and Ask the match | Done; commentary can arrive after its ball |
| M7 UI states and accessibility basics | Done; no formal accessibility audit |
| G1 Two instances with Redis | Done; checked with two local servers, the live link runs one |
| G2 AI innings summary | Done |
| Bonus: voice Ask the match | Done, in browsers with speech recognition |
| Bonus: wicket push notifications, offline scorecard | Not built |

Design, data model and trade-offs: [ARCHITECTURE.md](ARCHITECTURE.md).

![Live match on desktop](docs/screenshots/desktop.png)
![Commentary, predictions, ask and leaderboard on a phone](docs/screenshots/mobile.png)

## Features
- Accounts with fan and admin roles, checked on the server
- Live scoreboard and ball-by-ball feed over WebSockets, with replay after a disconnect
- Over predictions (10 points exact, 3 adjacent) and a leaderboard
- Fan chat with a 5-per-10-seconds limit and AI moderation
- AI commentary with a fact check, an AI-written phrase bank and a template fallback
- AI innings summary with 3 highlights when an innings ends
- "Ask the match", including voice input in supporting browsers

## How it works
```
React (Vercel) --REST--> FastAPI (Render, 1 instance) --> Neon PostgreSQL
               <--WS---   |- match simulator (leader only)
                          |- WebSocket hub
                          |- commentary task --> Groq (free tier)
                          |- Redis pub/sub (optional, for 2+ instances)
```

### How does a reconnecting fan get missed balls?
Every ball is saved with an increasing `seq` (assigned under a row lock) before it is sent.
The client reconnects with `/ws?matchId=demo&since=<last seq>`. The server adds the fan to
the room first (so new balls queue up), replays `seq > since` from the database, then sends
the queued balls, skipping any already replayed. No gaps, no duplicates.

### How is the AI stopped from inventing stats?
- **Ask:** the AI never writes an answer. Rules, or else the AI, only choose which fact is
  being asked; the server computes it from stored balls. Anything else is refused.
- **Commentary:** balls are narrated in batches by the model. The free quota is 100 requests a
  day per model, so when live generation is unavailable a line the AI wrote earlier is picked
  by the ball's outcome (`app/phrases.json`), with a plain template as the last resort.
  The model sees no player names or scores, only placeholders. Lines with
  digits, invented names, wrong outcomes or unrecorded details are replaced by a template.
  The word filter is a safety net, not a proof: unusual wording could still slip through.

### What breaks first at 100,000 fans?
The single backend process. It would have to push every ball to 100,000 sockets every
2.5 s from one event loop, and a small free instance runs out of memory long before that.
A mass reconnect would also queue up replay queries on a small database connection pool.
The hub can already run as several instances with Redis (below). Still needed: a load
balancer, a larger database pool and a cache of recent balls for replay. **Only 50
concurrent fans have been tested.**

### Running two instances
Set the same `REDIS_URL` and `DATABASE_URL` on both. Each instance reads balls from the
database and sends them to its own fans; chat and commentary are relayed by Redis pub/sub;
a Redis lock elects the one instance that runs the simulator and commentary, and another
takes over within a minute if it stops. The chat rate limit is shared too. If Redis is unreachable, each
instance carries on alone.

```powershell
uvicorn app.main:app --port 8000      # terminal 1
uvicorn app.main:app --port 8001      # terminal 2
python scripts/two_instances_check.py # terminal 3
```

## Measured
50 WebSocket clients on the deployed backend (27 Dec 2026): 10 of 10 balls reached every
client, no gaps or duplicates, 117 ms between fastest and slowest, replay in order.
This is the spread between fans, not the delay from server to screen.
Reproduce from `backend`: `python scripts/ws_check.py https://krikbuzz-live-global.onrender.com`

## Run locally
Needs Python 3.14, Node 24 and a Neon (or any PostgreSQL) database.
Copy `.env.example` to `.env` and fill in `DATABASE_URL`, `JWT_SECRET` (32+ characters),
`ADMIN_EMAIL`, `ADMIN_PASSWORD` (12+) and `GROQ_API_KEY` (optional).

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.create_admin
uvicorn app.main:app
```
```powershell
cd frontend
npm install
npm run dev
```
The frontend uses the deployed API unless `VITE_API_URL` is set in `frontend/.env`.
If your local server shares a database with a deployed one, set `SIMULATOR_ENABLED=false`.

## Tests
`cd backend` then `pytest`: scoring rules, auth and roles, predictions, chat, WebSocket
replay, AI fallbacks and the API contract. Database changes are rolled back.

## Limits
- The live demo runs one instance. The Ask rate limit is per instance.
- Free AI quota is small: after it runs out, commentary uses the phrase bank and chat
  moderation uses the local word filter.
- The demo loops; ball history is kept for the last 100 loops.

## Docs
[API contract](docs/api-contract.md), [architecture](docs/architecture.md),
[database](docs/database-schema.md), [decisions](docs/decisions.md),
[testing](docs/testing.md), [deployment](docs/deployment.md)

## AI usage log
**AI used to build this.** I built it with Claude (Anthropic) as a coding assistant and mentor,
and Claude wrote most of the application code, tests and documents. I set the goal, constraints
and working rules, ran the tests and checks on my machine, set up Neon, Render, Vercel, Groq and
Upstash, deployed, reported what failed, and committed and pushed the changes.

| Date (Dec 2026) | What the AI did | What was checked, and what went wrong |
|---|---|---|
| 25 | Read the problem statement, planned cards, wrote the docs skeleton | Plan followed card by card |
| 26 | Backend, database, auth, scoring, simulator, WebSocket hub | pytest; live 50-client check found balls missing for some fans, fixed |
| 27 | Predictions, chat, commentary, Ask, frontend | Commentary invented a fielder and field positions; checks made stricter |
| 27 | Phrase bank and innings summary | A placeholder was read as the word "out"; renamed and re-checked |
| 27 | Redis scaling, idle pause, documents | Two-server check, live checks |

**AI inside the app.** Groq free tier (`gpt-oss-120b`, `gpt-oss-20b`, `qwen3.8-27b`) for
commentary, summaries, question classification and moderation. The commentary bank in
`app/phrases.json` was written by the Groq models, except the wicket lines, written by Claude.

