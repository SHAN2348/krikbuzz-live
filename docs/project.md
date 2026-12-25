# Project

## Overview
Krikbuzz Live: live cricket match centre with AI and an always-running demo match (id `demo`).

## Features
Live scoreboard, ball-by-ball commentary, WebSocket updates with missed-ball replay,
signup/login with fan and admin roles, over predictions, leaderboard, fan chat,
AI moderation, AI commentary, Ask the Match AI.

## Stack
React, Vite, JavaScript, Tailwind, React Router, Axios, native WebSocket |
Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, Alembic | Neon PostgreSQL |
JWT + Argon2 | free-tier AI API.

## Non-functional requirements
- At least one ball every 3 seconds, continuously.
- Fans receive updates within 1 second (test with 50 clients).
- Mobile-first and accessible.
- AI failure never stops the match.

## Constraints
- Budget Rs 0. No paid API, no paid fallback.
- Deadline: 27 December 2026, 11:59 PM IST.
- The official problem statement's API contract is the source of truth.

## Evaluation priority
| Area | Points |
|---|---|
| Realtime: 50 clients on the live link, every ball within 1 s, reconnect replay | 20 |
| AI: grounded commentary and answers, guardrails | 18 |
| Predictions: locking, scoring, no double predictions | 15 |
| Engineering: contract and unit tests, docs, commits, UX | 15 |
| Live feed: sequenced balls, replay, correct scorecard | 12 |
| Auth and roles | 10 |
| Fan chat: realtime, rate limit, moderation | 10 |
| Bonus (working live: wicket push, offline PWA, voice Ask) | +30 |

Good to have: 2-instance scaling with Redis pub/sub; AI innings summary.

## Walkthrough questions to be ready for
1. How does a reconnecting fan get missed balls?
2. How do you stop the AI inventing stats?
3. What breaks first at 100,000 fans?

## Completion criteria
All P0 cards pass their acceptance tests on the deployed public URL.
