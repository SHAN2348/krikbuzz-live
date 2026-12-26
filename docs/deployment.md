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
