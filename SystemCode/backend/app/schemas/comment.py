from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum

class CommentType(str, Enum):
    WORK_NOTE = "Work note"
    ADDITIONAL_COMMENT = "Additional comment"

class CommentBase(BaseModel):
    comment: str = Field(..., description="The content of the comment")
    author: str = Field(..., description="The person who wrote the comment")
    type: CommentType = Field(..., description="Type of comment (Work note or Additional comment)")

class CommentCreate(CommentBase):
    ticket_id: str = Field(..., description="The incident number this comment belongs to")

class CommentResponse(CommentBase):
    id: int
    ticket_id: str
    created_at: datetime
    
    class Config:
        orm_mode = True
        from_attributes = True
