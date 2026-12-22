"""Database configuration, engine initialization, and session management."""
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Load environment variables
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./querymind.db").strip()

# SQLAlchemy 2.0 requires postgresql:// instead of the legacy postgres:// scheme used by some hosts
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# In serverless environments like Vercel, the root filesystem is read-only. Use /tmp instead.
is_serverless = bool(os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
if is_serverless and DATABASE_URL.startswith("sqlite:///./"):
    DATABASE_URL = "sqlite:////tmp/querymind.db"

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Dependency for obtaining database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_dialect_name() -> str:
    """Return the normalized SQL dialect name (sqlite, postgres, mysql, etc.)."""
    dialect = engine.dialect.name.lower()
    if dialect in ("sqlite", "sqlite3"):
        return "sqlite"
    if dialect in ("postgresql", "postgres"):
        return "postgres"
    if dialect in ("mysql", "mariadb"):
        return "mysql"
    return dialect
