# Architecture

    React (static host) --REST--> FastAPI (1 instance) --> Neon PostgreSQL
                      <--WS-----   |- simulator task
                                   |- connection manager (rooms per match)
                                   |- AI worker (queue) --> AI API

## Ball pipeline
1. One transaction: lock match row, seq = last_seq + 1, insert ball, update innings, commit.
2. Notify the hub. It reads balls after its last published seq from the database, in order.
3. It puts each on every fan's bounded queue (never waits for a slow fan).
Reading from the database means two writers (simulator, admin) cannot publish out of order.

## Reconnect (no gaps, no duplicates)
`/ws?matchId=demo&since=N`
1. The fan joins the room FIRST, so new balls queue up.
2. Replay balls with seq > N from the database.
3. Send queued live balls, skipping seq <= last sent.
No `since` means live only. A fan whose queue fills is closed (1013) and recovers by replay.

## AI
- Ask: rules or the model only classify the question; answers are computed from stored balls.
- Commentary: batched every 30 s while someone watches; placeholders for names; fact check.
- Quota or provider failure: template commentary built from ball data, marked source=template.
- Moderation failure: strict local filter, links refused.

## Several instances (optional, `REDIS_URL`)
`app/cluster.py`: Redis pub/sub relays events, a Redis lock elects the simulator leader.

## Scaling (later, not built)
A load balancer, connection pooling, read caching. 100,000 fans is NOT claimed. One process is the first limit.
