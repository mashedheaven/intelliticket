from sqlalchemy import Column, Integer, Text, CheckConstraint
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    name = Column(Text, nullable=False)
    email = Column(Text, nullable=False, unique=True)
    role = Column(Text, nullable=False)  # 'User', 'Technician', 'Admin'
    team = Column(Text)
    
    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('User', 'Technician', 'Admin')"),
        CheckConstraint("email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$'", name="valid_email"),
    )
