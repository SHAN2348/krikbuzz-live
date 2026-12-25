# Decisions
| # | Decision | Alternatives | Reason |
|---|---|---|---|
| 1 | Single FastAPI instance, one worker | Redis + many instances | Rs 0, simpler, correct ordering |
| 2 | In-memory broadcast, DB replay | Redis pub/sub | no paid dependency |
| 3 | Batched/prioritised AI commentary with labelled template fallback | one LLM call per ball | ~28,800+ balls/day exceeds free quotas |
| 4 | `cycle` on innings | resetting data each loop | looping demo keeps history and fair predictions |
| 5 | Argon2 for passwords | bcrypt | modern, memory-hard |
AI provider: not chosen yet (CARD 09).
