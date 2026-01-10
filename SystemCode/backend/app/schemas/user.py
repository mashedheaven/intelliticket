from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from enum import Enum

class UserRole(str, Enum):
    USER = "User"
    TECHNICIAN = "Technician"
    ADMIN = "Admin"

class UserBase(BaseModel):
    name: str = Field(..., description="Full name of the user")
    email: EmailStr = Field(..., description="Email address of the user")
    role: UserRole = Field(..., description="Role of the user")
    team: Optional[str] = Field(None, description="Team or department the user belongs to")

class UserCreate(UserBase):
    pass

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    team: Optional[str] = None

class UserResponse(UserBase):
    id: int
    
    class Config:
        orm_mode = True
        from_attributes = True
