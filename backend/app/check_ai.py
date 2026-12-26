"""Check the Groq key and model with two sample messages."""
import sys

from app.config import get_settings
from app.moderation import moderate

if not get_settings().groq_api_key:
    sys.exit("GROQ_API_KEY is empty in .env")
for text in ("What a brilliant cover drive!", "You are a worthless loser, nobody wants you here"):
    allowed, by = moderate(text)
    print("ALLOW" if allowed else "BLOCK", f"(decided by {by}):", text)
