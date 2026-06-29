from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from utils.project_root import PROJECT_ROOT

Base = declarative_base()

db_path = PROJECT_ROOT / "pipeline" / "flip_profit_calculator.db"
engine = create_engine(f"sqlite:///{db_path}", pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)

def init_db() -> None:
    from .db_models import Product
    Base.metadata.create_all(engine)

def create_session() -> Session:
    return SessionLocal()