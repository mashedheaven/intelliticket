from pydantic import BaseModel
from typing import Optional

class IssueResolutionBase(BaseModel):
    issue_category: str
    issue_sub_category: str
    possible_fix: str

class IssueResolutionCreate(IssueResolutionBase):
    pass

class IssueResolutionUpdate(IssueResolutionBase):
    pass

class IssueResolutionResponse(IssueResolutionBase):
    id: int
    
    class Config:
        from_attributes = True
