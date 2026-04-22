from sqlalchemy import Column, String, Integer, Float, JSON, Boolean, DateTime
from sqlalchemy.sql import func
from .database import Base

class Event(Base):
    __tablename__ = "events"

    event_id = Column(String, primary_key=True, index=True)
    store_id = Column(String, index=True)
    camera_id = Column(String)
    visitor_id = Column(String, index=True)
    event_type = Column(String)
    zone_id = Column(String)
    timestamp = Column(String)
    dwell_ms = Column(Integer)
    is_staff = Column(Boolean, default=False)
    confidence = Column(Float)
    event_metadata = Column(JSON)

class Session(Base):
    __tablename__ = "sessions"

    session_id = Column(String, primary_key=True, index=True)
    store_id = Column(String, index=True)
    visitor_id = Column(String, index=True)
    state = Column(String, default="ENTERED") # ENTERED, BROWSING, IN_QUEUE, PURCHASED, EXITED
    entry_time = Column(DateTime(timezone=True))
    exit_time = Column(DateTime(timezone=True), nullable=True)
    zones_visited = Column(JSON) # List of zone IDs
    total_dwell_sec = Column(Float, default=0.0)
    is_staff = Column(Boolean, default=False)
    has_purchased = Column(Boolean, default=False)

class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id = Column(String, primary_key=True, index=True)
    store_id = Column(String, index=True)
    timestamp = Column(DateTime(timezone=True), index=True)
    basket_value = Column(Float)
    visitor_id = Column(String, nullable=True) # Linked after correlation
