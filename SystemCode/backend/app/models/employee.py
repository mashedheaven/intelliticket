from sqlalchemy import Column, Integer, String, Text, Date, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class Employee(Base):
    __tablename__ = "employee"
    
    id = Column(Integer, primary_key=True)
    employee_id = Column(String(20), unique=True, nullable=False)
    name = Column(Text, nullable=False)
    email = Column(Text, unique=True, nullable=False)
    phone = Column(String(20))
    band = Column(String(10))
    department = Column(Text)
    designation = Column(Text)
    manager_email = Column(Text)
    date_joined = Column(Date)
    status = Column(Text, default="Active")
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    requested_incidents = relationship("Incident", foreign_keys="Incident.requester_employee_id", back_populates="requester")
    assigned_incidents = relationship("Incident", foreign_keys="Incident.assigned_to_employee_id", back_populates="assigned_to")
