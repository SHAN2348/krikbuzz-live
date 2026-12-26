# Troubleshooting
| Problem | Fix |
|---|---|
| `code` not recognised | VS Code installer option "Add to PATH", or reinstall; restart terminal |
| `git` not recognised | install Git for Windows; restart VS Code |
| "Author identity unknown" | set git config user.name and user.email |
| LF/CRLF warning on git add | harmless on Windows |

## Flaky WebSocket test (fixed, CARD 09)
`test_websocket_route` could fail with CancelledError under load: socket cleanup used
`gather`, which hid the cancellation. `app/routes/ws.py` now uses `asyncio.wait`.
