from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os

DATABASE_URL = "sqlite:///./data/complisense.db"
os.makedirs("./data", exist_ok=True)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class CrawlLog(Base):
    __tablename__ = "crawl_logs"
    id = Column(Integer, primary_key=True, index=True)
    source_url = Column(String, index=True)
    content_hash = Column(String, unique=True, index=True)
    scraped_at = Column(DateTime, default=datetime.utcnow)

class PolicyDocument(Base):
    __tablename__ = "policy_documents"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, unique=True, index=True)
    clause_count = Column(Integer, default=0)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    authority = Column(String)
    title = Column(String)
    notification_no = Column(String)
    category = Column(String)
    effective_date = Column(String)
    is_compliance_obligation = Column(Boolean)
    summary = Column(String)
    obligation_impact = Column(String)
    severity = Column(String)
    status = Column(String) # UPDATE_REQUIRED, NEW_POLICY_NEEDED, NO_ACTION
    created_at = Column(DateTime, default=datetime.utcnow)
    delta_report = Column(String) # JSON containing diff/details

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
