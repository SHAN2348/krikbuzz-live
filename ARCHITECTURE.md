# Architecture

## Diagram
```mermaid
flowchart LR
  Fan["Fan's browser<br/>React on Vercel"]
  subgraph API["FastAPI on Render (one instance live)"]
    REST["REST routes"]
    Hub["WebSocket hub"]
    Sim["Match simulator"]
    AI["Commentary and summary task"]
  end
  DB[("Neon PostgreSQL")]
  Groq["Groq free tier"]
  Redis[("Redis, optional")]
  Fan -- REST --> REST
  Hub -- balls, chat, commentary --> Fan
  Sim -- save ball --> DB
  Hub -- read balls after last seq --> DB
  REST --> DB
  AI --> DB
  AI --> Groq
  REST -- moderation, question type --> Groq
  Hub -. several instances .- Redis
```

## Data model
```mermaid
erDiagram
  users ||--o{ predictions : makes
  users ||--o{ chat_messages : writes
  matches ||--o{ innings : has
  matches ||--o{ balls : has
  matches ||--o{ chat_messages : has
  innings ||--o{ balls : contains
  innings ||--o{ predictions : receives
  predictions ||--o| prediction_scores : scored
```

| Table | Holds | Rules enforced by the database |
|---|---|---|
| users | name, email, Argon2 hash, role | unique email; role is fan or admin |
| matches | teams, loop number, last seq | |
| innings | totals and summary | unique (match, loop, number) |
| balls | every delivery and its commentary | unique (match, seq) |
| predictions | one fan, one over, one bucket | unique (user, innings, over) |
| prediction_scores | points | one per prediction; 0, 3 or 10 |
| chat_messages | match chat | |

## Ball pipeline
1. One transaction: lock the match row, `seq = last_seq + 1`, insert the ball, update the innings,
   and score predictions when an over ends.
2. The hub reads balls after its last published seq from the database, in order.
3. Each goes on every fan's bounded queue. A slow fan is disconnected and recovers by replay.

## Reconnect
`/ws?matchId=demo&since=N`: join the room first, replay `seq > N` from the database, then send
queued live balls, skipping any already sent.

## AI guardrails
- Ask: rules or the model only choose the type of question; the server computes the answer.
- Commentary: the model writes placeholders for names; a check rejects lines that do not match
  the ball; fallback is a bank of AI-written lines, then a plain template.
- Summaries: numbers and names must match the computed facts.
- Moderation: local filter, then the model; if the model is unavailable, stricter local rules.

## Trade-offs
| Choice | Benefit | Cost |
|---|---|---|
| Database is the source of order | no gaps or duplicates, survives restarts | a read for every publish |
| One live instance | free and simple | it is the first limit under load |
| Batched commentary | fits about 100 AI requests a day per model | a line can arrive after its ball |
| Demo pauses when unused | stays within free database hours until judging ends | seq does not advance while nobody is there |
| Redis is optional and fails open | a Redis outage never stops the match | instances may act alone for a while |
| Token in the browser, no refresh or login rate limit | simple | weaker than a production setup |

More decisions: [docs/decisions.md](docs/decisions.md).

## What breaks first at 100,000 fans
The WebSocket server: a small instance cannot hold that many connections, and a mass reconnect
queues replay queries on a small connection pool. It would need a load balancer in front of many
instances, a larger pool and a cache of recent balls. Only 50 concurrent fans have been tested.
