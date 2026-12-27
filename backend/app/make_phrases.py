"""Ask the AI once to write a bank of commentary lines, keep only the faithful ones.

Run:  python -m app.make_phrases     (uses 3 requests; writes app/phrases.json)
"""
import json
import sys
import time

from app.ai import ask_ai
from app.commentary import PHRASES_FILE, is_faithful, load_phrases, models, outcome_key
from app.config import get_settings
from app.models import Ball


def sample(runs=0, extra=None, dismissal=None) -> Ball:
    return Ball(seq=1, batter="B", bowler="W", runs_bat=runs, extra_type=extra,
                extra_runs=1 if extra else 0, is_wicket=dismissal is not None,
                dismissal=dismissal, player_out="B" if dismissal else None)


GROUPS = [
    {"run0": ("no run, dot ball", sample()), "run1": ("one run", sample(1)),
     "run2": ("two runs", sample(2)), "run3": ("three runs", sample(3))},
    {"run4": ("a four", sample(4)), "run6": ("a six", sample(6)),
     "wide": ("a wide", sample(extra="wide")),
     "noball": ("a no-ball", sample(extra="noball")),
     "legbye": ("one leg bye", sample(extra="legbye"))},
    {f"wicket-{kind}": (f"wicket, {kind}", sample(dismissal=kind))
     for kind in ("bowled", "caught", "lbw", "run out", "stumped")},
]

SYSTEM = (
    "You are a lively cricket commentator. For each key write 10 different sentences of "
    "8 to 16 words describing that outcome. Every sentence must contain {batter} (for "
    "wickets use {out}); you may use {bowler}. For caught, run out and stumped mention "
    "the bowler only as 'off {bowler}'. Never write digits, other names, shot types, "
    "field positions, fielders, leg or off side, pitch, pace, crowd or weather. "
    'Return only JSON: {"<key>": ["...", ...]}.'
)


def main() -> None:
    if not get_settings().groq_api_key:
        sys.exit("GROQ_API_KEY is empty in .env")
    bank = load_phrases()  # running again adds to what is already there
    for number, group in enumerate(GROUPS):
        if number:
            time.sleep(40)  # stay inside the tokens-per-minute limit
        wanted = json.dumps({key: meaning for key, (meaning, _) in group.items()})
        data = None
        for model in models():
            reply = ask_ai(SYSTEM, wanted, model=model, max_tokens=4000, timeout=60)
            try:
                data = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
                break
            except (ValueError, AttributeError):
                continue
        if not data:
            print("No usable reply for:", ", ".join(group))
            continue
        for key, (_, ball) in group.items():
            assert outcome_key(ball) == key
            good = [line.strip() for line in data.get(key, [])
                    if isinstance(line, str) and is_faithful(line.strip(), ball)]
            bank[key] = list(dict.fromkeys(bank.get(key, []) + good))
            print(f"{key:18} {len(bank[key])} lines")
    PHRASES_FILE.write_text(json.dumps(bank, indent=1), encoding="utf-8")
    print(f"Saved {sum(map(len, bank.values()))} lines to {PHRASES_FILE.name}")


if __name__ == "__main__":
    main()
