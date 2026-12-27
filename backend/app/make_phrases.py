"""Ask the AI once to write a bank of commentary lines, keep only the faithful ones.

Run:  python -m app.make_phrases     (uses 3 requests; writes app/phrases.json)
"""
import json
import sys
import time

from app.ai import ask_ai
from app.commentary import PHRASES_FILE, is_faithful, load_phrases, models, outcome_key

ENOUGH = 5  # a key with this many good lines is not asked for again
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
    "8 to 16 words describing that outcome. {batter}, {bowler} and {dismissed} stand for "
    "people's names, never for words. For runs and leg byes name {batter}. For a wide or "
    "no-ball name {bowler}. For a wicket, start every sentence with '{dismissed} is' and "
    "do not use {batter}. For caught, run out and stumped mention the bowler only as "
    "'off {bowler}'. Never write digits, other names, shot types, field positions, "
    "fielders, leg or off side, pitch, pace, stumps, crowd or weather. "
    'Return only JSON: {"<key>": ["...", ...]}.'
)


def main() -> None:
    if not get_settings().groq_api_key:
        sys.exit("GROQ_API_KEY is empty in .env")
    balls = {key: ball for group in GROUPS for key, (_, ball) in group.items()}
    old = load_phrases()
    # drop any saved line that no longer passes the check
    bank = {key: [x for x in old.get(key, []) if is_faithful(x, ball)]
            for key, ball in balls.items()}
    calls = 0
    for group in GROUPS:
        needed = {key: item for key, item in group.items() if len(bank[key]) < ENOUGH}
        if not needed:
            continue
        if calls:
            time.sleep(40)  # stay inside the tokens-per-minute limit
        calls += 1
        wanted = json.dumps({key: meaning for key, (meaning, _) in needed.items()})
        data = None
        for model in models():
            reply = ask_ai(SYSTEM, wanted, model=model, max_tokens=4000, timeout=60)
            try:
                data = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
                break
            except (ValueError, AttributeError):
                continue
        if not data:
            print("No usable reply for:", ", ".join(needed))
            continue
        for key, (_, ball) in needed.items():
            assert outcome_key(ball) == key
            written = [x.strip() for x in data.get(key, []) if isinstance(x, str)]
            bank[key] = list(dict.fromkeys(
                bank[key] + [x for x in written if is_faithful(x, ball)]))
            if not bank[key] and written:
                print(f"  rejected example for {key}: {written[0]}")
    for key, lines in bank.items():
        print(f"{key:18} {len(lines)} lines")
    PHRASES_FILE.write_text(json.dumps(bank, indent=1), encoding="utf-8")
    print(f"Saved {sum(map(len, bank.values()))} lines to {PHRASES_FILE.name}")


if __name__ == "__main__":
    main()
