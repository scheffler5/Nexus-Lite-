from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# Ensure data directory exists
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Database URL Selection: Postgres -> SQLite
POSTGRES_URL = os.environ.get("POSTGRES_URL")

if POSTGRES_URL:
    SQLALCHEMY_DATABASE_URL = POSTGRES_URL
    print(f"📊 [DB] Connecting to PostgreSQL")
    # Postgres requires psycopg2
    engine = create_engine(SQLALCHEMY_DATABASE_URL)
else:
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'nexus.db')}"
    print(f"📊 [DB] Connecting to SQLite (Local)")
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
    )

# Session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base Model
Base = declarative_base()

def init_db():
    """Create tables if they don't exist"""
    Base.metadata.create_all(bind=engine)
