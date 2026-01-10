from pydantic import BaseModel, Field
from typing import Optional

class IssueCategoryBase(BaseModel):
    keywords: Optional[str] = None
    support_group: Optional[str] = None
    clarification_questions: Optional[str] = None

class IssueCategoryCreate(IssueCategoryBase):
    issue_category: str = Field(..., description="The name of the issue category")

class IssueCategoryUpdate(IssueCategoryBase):
    pass

class IssueCategoryResponse(IssueCategoryCreate):
    class Config:
        orm_mode = True
        from_attributes = True
