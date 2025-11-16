from sqlmodel import SQLModel, create_engine, Session
from dotenv import load_dotenv
import os
from sqlalchemy import event

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")
engine = create_engine(DATABASE_URL, echo=True)
#engine = create_engine(DATABASE_URL, echo=False) #for production echo=True : SQLAlchemy logs every query it sends to the database.

@event.listens_for(engine, "connect") #solite had foreign_keys = OFF by default apparently
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
