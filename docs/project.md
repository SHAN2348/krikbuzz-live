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
WebSockets 20, AI 18, predictions 15, engineering 15 (other items: to be added).

## Completion criteria
All P0 cards pass their acceptance tests on the deployed public URL.
