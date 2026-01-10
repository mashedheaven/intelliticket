from sqlalchemy import Column, Text
from app.database import Base

class IssueCategory(Base):
    __tablename__ = "issue_categorization"
    
    issue_category = Column(Text, primary_key=True)
    keywords = Column(Text)
    support_group = Column(Text)
    clarification_questions = Column(Text)
