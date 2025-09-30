from sqlmodel import SQLModel, create_engine
from app.config import DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

def init_db():
    from app import models
    SQLModel.metadata.create_all(engine)

