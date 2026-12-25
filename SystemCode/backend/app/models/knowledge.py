from sqlalchemy import Column, Integer, Text, DateTime, func, Index
from sqlalchemy.dialects.postgresql import ARRAY  # the general ARRAY can't search by tag
from app.database import Base

class KnowledgeArticle(Base):
    __tablename__ = "knowledge_articles"
    
    id = Column(Integer, primary_key=True)
    title = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(ARRAY(Text), default=[])
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now())
    
    # Index for faster tag-based searches
    __table_args__ = (
        Index('idx_knowledge_articles_tags', tags, postgresql_using='gin'),
    )
