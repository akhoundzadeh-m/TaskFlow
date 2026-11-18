from app.config import DATABASE_PATH
from app.db.models import Base

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

database_url = URL.create(
    drivername="sqlite",
    database=str(DATABASE_PATH)
)

engine = create_engine(database_url)
SessionFactory = sessionmaker(bind=engine)

def initialize_database() -> None:
    Base.metadata.create_all(engine)