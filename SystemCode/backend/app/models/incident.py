from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
from datetime import datetime

class Incident(Base):
    __tablename__ = "incidents"
    
    number = Column(String(20), primary_key=True)
    priority = Column(String(20))
    state = Column(String(20))
    short_description = Column(Text)
    task_type = Column(String(20))
    tower = Column(String(50))
    description = Column(Text)
    configuration_item = Column(String(100))
    impact = Column(String(100))
    root_cause = Column(String(100))
    urgency = Column(String(20))
    severity = Column(String(20))
    business_impact = Column(Text)
    resolution_codes = Column(String(100))
    resolution_notes = Column(Text)
    ci_root_cause = Column(String(100))
    comments_work_notes = Column(Text)
    reopen_date = Column(DateTime)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)
    classified_category = Column(Text)
    classified_sub_category = Column(Text)
    resolution_date_time = Column(DateTime)
    
    # Requester details
    requester_employee_id = Column(String(20), ForeignKey("employee.employee_id"))
    requester_name = Column(Text)
    requester_email = Column(Text)
    requester_phone = Column(String(20))
    
    # Assigned-to details
    assigned_to_employee_id = Column(String(20), ForeignKey("employee.employee_id"))
    assigned_to_name = Column(Text)
    assigned_to_email = Column(Text)
    
    # Relationships
    requester = relationship("Employee", foreign_keys=[requester_employee_id], back_populates="requested_incidents")
    assigned_to = relationship("Employee", foreign_keys=[assigned_to_employee_id], back_populates="assigned_incidents")
    comments = relationship("Comment", back_populates="incident", cascade="all, delete-orphan")
