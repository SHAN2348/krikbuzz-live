from alembic import context
from sqlalchemy import create_engine

from app.config import get_settings
from app.models import Base

url = get_settings().database_url
if not url:
    raise RuntimeError("DATABASE_URL is not set. Add it to the .env file.")

with create_engine(url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
