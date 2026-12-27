# Krikbuzz Live
A real-time cricket match centre with AI, built for AccioJob India AI Open Round 2.

- **App:** https://krikbuzz-live-global.vercel.app
- **API:** https://krikbuzz-live-global.onrender.com/api/health

The free backend sleeps when idle, so the first visit can take about a minute.
A demo match (`demo`, two fictional teams) then plays in a loop, one ball every 2.5 s.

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
takes over if it stops. The chat rate limit is shared too. If Redis is unreachable, each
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
