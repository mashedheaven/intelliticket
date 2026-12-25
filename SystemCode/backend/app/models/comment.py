from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from app.database import Base
from datetime import datetime

class Comment(Base):
    __tablename__ = "comments"
    
    id = Column(Integer, primary_key=True)
    ticket_id = Column(String(20), ForeignKey("incidents.number"), nullable=False)
    comment = Column(Text, nullable=False)
    author = Column(Text, nullable=False)
    type = Column(Text, nullable=False)  # 'Work note' or 'Additional comment'
    created_at = Column(DateTime, default=datetime.now)
    
    # Relationship to incident
    incident = relationship("Incident", back_populates="comments")
    
    # Constraint for type
    __table_args__ = (
        CheckConstraint("type IN ('Work note', 'Additional comment')"),
    )
