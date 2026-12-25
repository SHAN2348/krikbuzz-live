# Database schema (draft, finalised in CARD 02)

| Table | Key columns | Constraints |
|---|---|---|
| users | id, username/email, password_hash, role, created_at | unique login, role in (fan, admin) |
| matches | id (text, `demo`), teams, status, cycle, last_seq | |
| innings | id, match_id, cycle, number, runs, wickets, legal_balls | unique(match_id, cycle, number) |
| balls | id, match_id, innings_id, seq, over, ball, runs, extra_type, wicket, batter, bowler, commentary, commentary_status | unique(match_id, seq), index(match_id, seq) |
| predictions | id, user_id, innings_id, over, bucket | unique(user_id, innings_id, over) |
| prediction_scores | id, prediction_id, points | unique(prediction_id) |
| chat_messages | id, match_id, user_id, body, created_at | index(match_id, created_at) |

`cycle` exists because the demo match loops: over 5 of loop 2 is not over 5 of loop 1.
Migrations: Alembic only. Never drop/recreate tables in production.
