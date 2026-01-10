from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class KnowledgeArticleBase(BaseModel):
    title: str = Field(..., description="Title of the knowledge article")
    content: str = Field(..., description="Content of the knowledge article")
    tags: Optional[List[str]] = Field(default=[], description="Tags associated with the article")

class KnowledgeArticleCreate(KnowledgeArticleBase):
    pass

class KnowledgeArticleUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[List[str]] = None

class KnowledgeArticleResponse(KnowledgeArticleBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True
        from_attributes = True
