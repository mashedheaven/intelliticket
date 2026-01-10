# Ticket schema / DB model
# ticket_model.py
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr

# Import Base from main.py to ensure consistent metadata
from main import Base

class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    PENDING = "pending"

class TicketPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TicketCategory(str, enum.Enum):
    SOFTWARE = "software"
    HARDWARE = "hardware"
    NETWORK = "network"
    ACCESS = "access"
    OTHER = "other"

class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(50), nullable=True)  # Will be filled by classifier
    status = Column(String(20), default=TicketStatus.OPEN.value)
    priority = Column(String(20), default=TicketPriority.MEDIUM.value)
    created_by = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    assigned_to = Column(String(100), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolution = Column(Text, nullable=True)
    feedback = Column(Text, nullable=True)
    satisfaction_rating = Column(Integer, nullable=True)
    auto_resolved = Column(Boolean, default=False)
    sentiment_score = Column(Float, nullable=True)  # NLP-derived sentiment

    def __repr__(self):
        return f"<Ticket(id={self.id}, title='{self.title}', status='{self.status}')>"

# Pydantic models for API request/response validation
class TicketBase(BaseModel):
    title: str
    description: str
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = TicketPriority.MEDIUM

class TicketCreate(TicketBase):
    created_by: str

class TicketUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[TicketCategory] = None
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    assigned_to: Optional[str] = None
    resolution: Optional[str] = None

class TicketResponse(TicketBase):
    id: int
    status: TicketStatus
    created_by: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    assigned_to: Optional[str] = None
    resolved_at: Optional[datetime] = None
    resolution: Optional[str] = None
    feedback: Optional[str] = None
    satisfaction_rating: Optional[int] = None
    auto_resolved: bool
    sentiment_score: Optional[float] = None

    class Config:
        orm_mode = True

class TicketFeedback(BaseModel):
    feedback: str
    satisfaction_rating: int = Field(ge=1, le=5)
