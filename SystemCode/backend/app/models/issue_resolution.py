from sqlalchemy import Column, Integer, String, Text, Index, UniqueConstraint
from app.database import Base

class IssueResolution(Base):
    __tablename__ = "issue_resolution"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    issue_category = Column(String(255), nullable=False)
    issue_sub_category = Column(String(255), nullable=False)
    possible_fix = Column(Text, nullable=False)
    
    # Indexes and unique constraint
    __table_args__ = (
        Index('idx_issue_resolution_category', 'issue_category'),
        Index('idx_issue_resolution_category_subcategory', 'issue_category', 'issue_sub_category'),
        UniqueConstraint('issue_category', 'issue_sub_category', 'possible_fix', name='unique_issue_combination'),
    )
