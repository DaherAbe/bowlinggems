
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session, DeclarativeBase
from dotenv import load_dotenv

load_dotenv()

class Base(DeclarativeBase):
    pass

MYSQL_URL = os.getenv("MYSQL_URL")
if MYSQL_URL:
    engine = create_engine(MYSQL_URL, pool_pre_ping=True, echo=False, future=True)
else:
    engine = create_engine("sqlite:///bowlinggems.db", echo=False, future=True)

SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))
