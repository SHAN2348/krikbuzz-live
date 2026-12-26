"""Create the demo match if it does not exist."""
from sqlalchemy.orm import Session

from app.database import get_engine
from app.services.match_service import ensure_match

with Session(get_engine()) as db:
    match = ensure_match(db)
    print("Match ready:", match.id, "-", match.team_a, "v", match.team_b)
