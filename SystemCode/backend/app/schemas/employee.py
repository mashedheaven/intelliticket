from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Union
from datetime import date, datetime

class EmployeeBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    band: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    manager_email: Optional[str] = None  # Changed from EmailStr to str to accept any value including NaN
    date_joined: Optional[date] = None
    status: Optional[str] = "Active"

class EmployeeCreate(EmployeeBase):
    employee_id: str

class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    band: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    manager_email: Optional[str] = None  # Changed from EmailStr to str
    date_joined: Optional[date] = None
    status: Optional[str] = None

class EmployeeResponse(EmployeeBase):
    id: int
    employee_id: str
    # Not every imported record has them, and one without would make the whole list fail
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
