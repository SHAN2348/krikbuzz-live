import sys

from app.database import check_connection

try:
    print("Database OK:", check_connection())
except Exception as exc:
    # Print only the error type and first line, never the connection string.
    print("Database FAILED:", type(exc).__name__, str(exc).splitlines()[0])
    sys.exit(1)