"""Check the Groq key and model with two sample messages."""
import sys

from app.ai import ask_ai
from app.commentary import ai_lines, models
from app.config import get_settings
from app.models import Ball
from app.moderation import moderate

if not get_settings().groq_api_key:
    sys.exit("GROQ_API_KEY is empty in .env")
for text in ("What a brilliant cover drive!", "You are a worthless loser, nobody wants you here"):
    allowed, by = moderate(text)
    print("ALLOW" if allowed else "BLOCK", f"(decided by {by}):", text)

sample = [Ball(seq=1, batter="A. Rane", bowler="J. Arul", runs_bat=4, extra_runs=0,
               extra_type=None, is_wicket=False),
          Ball(seq=2, batter="A. Rane", bowler="J. Arul", runs_bat=0, extra_runs=0,
               extra_type=None, is_wicket=True, dismissal="caught", player_out="A. Rane")]
lines = ai_lines(sample)
print(f"Commentary: {len(lines)} of {len(sample)} AI lines passed the fact check")
for line in lines.values():
    print(" ", line)

for model in models():
    reply = ask_ai("Reply with the single word OK.", "ping", model=model, timeout=15)
    print(f"Model {model}: {'working' if reply else 'NOT WORKING'}")
