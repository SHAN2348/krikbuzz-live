# Deployment (checked 25 Dec 2026; re-check before CARD 15)
| Part | Candidate | Watch out for |
|---|---|---|
| Frontend | Vercel Hobby or other free static host | limits not yet checked |
| Backend | Render free web service | sleeps after 15 min without inbound traffic, ~1 min to wake, ephemeral disk |
| Database | Neon Free | 100 CU-hours per project per month, 1 GB storage, 5 GB transfer |
| AI | Groq or Gemini free tier | low daily request caps; confirm in your own console |

Always-on demo on Neon: 0.25 CU x 24 h x 30 days = 180 CU-hours, above the 100 free.
Continuous writing would use one month's allowance in about 16 days; it resets monthly.
Keep-alive pings: on during judging only, off afterwards so the server and database can sleep.
Do not use Render's free Postgres (expires after 30 days).

Environment variables: see .env.example. Build steps: added in CARD 15.

## AI quota (check console.groq.com/settings/limits)
Optional variables: GROQ_COMMENTARY_MODEL (default openai/gpt-oss-120b),
COMMENTARY_INTERVAL_SECONDS (default 30). At 100 requests/day, 30 s batches give
about 50 minutes of AI commentary a day; after that lines are labelled templates.
Raise the interval to stretch it.

## Frontend on Vercel (CARD 11)
1. Import the GitHub repo, set Root Directory to `frontend` (preset: Vite). No env variables needed.
2. On Render set `CORS_ORIGINS=http://localhost:5173,https://<your-app>.vercel.app` (no trailing slash).
3. `VITE_API_URL` overrides the backend address (default: the Render URL).

## Migrations
Render does not run them. Run `alembic upgrade head` against Neon BEFORE pushing code
that needs a new column (0003 adds innings.summary).
