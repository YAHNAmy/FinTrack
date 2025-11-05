from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# Для разработки - используем SQLite если PostgreSQL недоступен
use_sqlite = os.getenv("USE_SQLITE", "true").lower() == "true"

if use_sqlite:
    SQLALCHEMY_DATABASE_URL = "sqlite:///./fintrack.db"
else:
    SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://fintrack_user:password@localhost:5432/fintrack")

if use_sqlite:
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL, 
        connect_args={"check_same_thread": False}
    )
else:
    engine = create_engine(SQLALCHEMY_DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
