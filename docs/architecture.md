# Architecture

    React (static host) --REST--> FastAPI (1 instance) --> Neon PostgreSQL
                      <--WS-----   |- simulator task
                                   |- connection manager (rooms per match)
                                   |- AI worker (queue) --> AI API

## Ball pipeline
1. One transaction: lock match row, seq = last_seq + 1, insert ball, update innings, commit.
2. Publish the ball to each client's bounded queue (never await a slow client).
3. Queue commentary for the AI worker; publish it later as a separate event.

## Reconnect (no gaps, no duplicates)
`/ws?matchId=demo&since=N`
1. Register the client's live queue FIRST (live events buffer there).
2. Read balls with seq > N from the database and send them in order.
3. Drain the queue, skipping seq <= last sent. Then stream live.
The client also ignores any seq it has already processed.
A client whose queue overflows is disconnected and recovers through replay.

## AI
- Numbers come from SQL/Python. The LLM only words verified facts.
- Commentary is batched and prioritised (wickets, fours, sixes first).
- Quota or provider failure: template commentary built from ball data, marked source=template.
- Moderation failure: strict local filter, documented and logged.

## Scaling (later, not built)
Redis/Postgres pub-sub between instances, a single leader for the simulator,
connection pooling, read caching. 100,000 fans is NOT claimed. One process is the first limit.
