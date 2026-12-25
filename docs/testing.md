# Testing
- Unit (pytest): scoring, extras, over completion, prediction points (10/3/0).
- Integration: auth, roles, prediction locking, duplicate submission, chat rate limit.
- Contract: every endpoint against the problem statement.
- WebSocket: multiple clients, disconnect, reconnect with since, no gaps/duplicates, replay under live load.
- Load: 50 clients, measure publish-to-receive latency.
- Manual: phone layout, keyboard navigation, AI provider switched off.

## Results log
| Date | Card | Test | Result |
|---|---|---|---|
