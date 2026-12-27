# Decisions
| # | Decision | Alternatives | Reason |
|---|---|---|---|
| 1 | Single FastAPI instance, one worker | Redis + many instances | Rs 0, simpler, correct ordering |
| 2 | In-memory broadcast, DB replay | Redis pub/sub | no paid dependency |
| 3 | Batched/prioritised AI commentary with labelled template fallback | one LLM call per ball | ~28,800+ balls/day exceeds free quotas |
| 4 | `cycle` on innings | resetting data each loop | looping demo keeps history and fair predictions |
| 5 | Argon2 for passwords | bcrypt | modern, memory-hard |
| 6 | Over numbers are 1-based; any over not yet started can be predicted | next over only | statement does not specify; server still enforces the lock |
| 7 | "3 for the next one" = the adjacent bucket | - | 6-10 is adjacent to both; 0-5 vs 11+ scores 0 |
| 8 | Backend and database in the same region (Singapore) | other regions | 1 s delivery target, fans in India |

| 9 | Synchronous SQLAlchemy, database work in threads | async engine | simpler on Windows; event loop stays free |
| 10 | Constraints enforce no duplicate seq, prediction or score | application checks only | safe under concurrent requests |

| 11 | Simulator state derived from the last stored ball | in-memory state | survives restarts |
| 12 | Keep balls for 100 loops; keep innings, predictions, points | keep everything | 1 GB free storage, small replay from seq 0 |

| 13 | Hub publishes by reading the DB after its cursor | pass saved objects to the hub | strict order with several writers |

| 14 | Score an over in the same transaction as its last ball | background job | exactly once, never lost |

| 15 | Word filter, then Groq moderation; stricter local rules if AI fails | reject all chat when AI is down | chat keeps working without accepting obvious abuse |
| 16 | Commentary on gpt-oss-120b, batches every 30 s, only while watched; model sees placeholders, lines are fact-checked | one call per ball | free quota about 100 requests/day per model; no invented names or numbers |
| 17 | Ask the match: AI/rules only classify the question; answers built from stored balls | let the LLM write the answer from the data | a model cannot invent a number it never writes |
| 18 | AI-written phrase bank behind live commentary; second free model as fallback | templates only | 100 requests/day cannot cover every ball live |
| 19 | Optional Redis: pub/sub for chat/commentary, lock-elected simulator, shared chat limit; fail open | sticky sessions; Redis required | two instances act as one; a Redis outage never stops the match |

AI provider: Groq free tier, openai/gpt-oss-20b. No paid fallback.
