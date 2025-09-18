from sqlmodel import SQLModel, create_engine
from app.config import DATABASE_URL

# SQLite necesita check_same_thread=False para algunos usos en Flask
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

def init_db():
    from app import models  # noqa: F401 — asegura que se importen los modelos
    SQLModel.metadata.create_all(engine)

