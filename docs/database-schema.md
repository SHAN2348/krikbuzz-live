# Database schema (migration 0001)
Code: backend/app/models.py. Change the schema only through a new Alembic migration.

| Table | Purpose | Key constraints and indexes |
|---|---|---|
| users | fans and admins | unique email; role fan/admin |
| matches | teams, status, demo loop `cycle`, `last_seq` | string id (`demo`) |
| innings | totals per innings per loop | unique(match_id, cycle, number); number 1/2 |
| balls | every delivery and its commentary | unique(match_id, seq) = replay index; index(innings_id, over_number) |
| predictions | one fan, one over | unique(user_id, innings_id, over_number); bucket check |
| prediction_scores | points awarded | unique(prediction_id); points 0/3/10 |
| chat_messages | match chat | index(match_id, created_at), (user_id, created_at) |

`extra_runs` + `runs_bat` = runs from a delivery. Wides and no-balls are not legal balls.
Both innings rows of a loop are created when it starts, so fans can predict innings 2 early.

## Migration 0003
`innings.summary` (JSON, null until written). `balls.commentary_status` also allows 'bank'.
