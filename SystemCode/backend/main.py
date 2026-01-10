from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy import create_engine, Column, Integer, String, Text, ARRAY, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from pydantic import BaseModel, EmailStr, validator, Field
from typing import List, Optional, Any
import os
from dotenv import load_dotenv
from datetime import datetime
from enum import Enum
from app.api.endpoints import incidents_router, comments_router, knowledge_router, categories_router, users_router, chatbot_router,issue_resolution_router,employee_router,classifier_router
from app.database import engine, Base
from sqlalchemy import text

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="ITMS API",
    description="API for PostgreSQL database operations with future classifier chatbot integration",
    version="1.0.0"
)

# Database connection settings
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:itmsdev123@localhost/itmsdev")

# Create SQLAlchemy engine and session
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Enum classes for validation
class CommentType(str, Enum):
    WORK_NOTE = "Work note"
    ADDITIONAL_COMMENT = "Additional comment"

class UserRole(str, Enum):
    USER = "User"
    TECHNICIAN = "Technician"
    ADMIN = "Admin"

# SQLAlchemy Models based on your database schema
class Incident(Base):
    __tablename__ = "incidents"
    
    number = Column(String(20), primary_key=True)
    priority = Column(String(20))
    state = Column(String(20))
    short_description = Column(Text)
    task_type = Column(String(20))
    tower = Column(String(50))
    description = Column(Text)
    configuration_item = Column(String(100))
    impact = Column(String(100))
    root_cause = Column(String(100))
    urgency = Column(String(20))
    severity = Column(String(20))
    business_impact = Column(Text)
    resolution_codes = Column(String(100))
    resolution_notes = Column(Text)
    ci_root_cause = Column(String(100))
    comments_work_notes = Column(Text)
    reopen_date = Column(DateTime)
    created_at = Column(DateTime)
    updated_at = Column(DateTime)
    classified_category = Column(Text)
    
    # Relationship to comments
    comments = relationship("Comment", back_populates="incident")

class Comment(Base):
    __tablename__ = "comments"
    
    id = Column(Integer, primary_key=True)
    ticket_id = Column(String(20), ForeignKey("incidents.number"))
    comment = Column(Text, nullable=False)
    author = Column(Text, nullable=False)
    type = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    
    # Relationship to incident
    incident = relationship("Incident", back_populates="comments")

class IssueCategory(Base):
    __tablename__ = "issue_categorization"
    
    issue_category = Column(Text, primary_key=True)
    keywords = Column(Text)
    support_group = Column(Text)
    clarification_questions = Column(Text)

class KnowledgeArticle(Base):
    __tablename__ = "knowledge_articles"
    
    id = Column(Integer, primary_key=True)
    title = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(ARRAY(Text), default=[])
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    name = Column(Text, nullable=False)
    email = Column(Text, nullable=False, unique=True)
    role = Column(Text, nullable=False)
    team = Column(Text)

# Pydantic models for request/response
class IncidentBase(BaseModel):
    priority: Optional[str] = None
    state: Optional[str] = None
    short_description: Optional[str] = None
    task_type: Optional[str] = None
    tower: Optional[str] = None
    description: Optional[str] = None
    configuration_item: Optional[str] = None
    impact: Optional[str] = None
    root_cause: Optional[str] = None
    urgency: Optional[str] = None
    severity: Optional[str] = None
    business_impact: Optional[str] = None
    resolution_codes: Optional[str] = None
    resolution_notes: Optional[str] = None
    ci_root_cause: Optional[str] = None
    comments_work_notes: Optional[str] = None
    classified_category: Optional[str] = None

class IncidentCreate(IncidentBase):
    number: str

class IncidentUpdate(IncidentBase):
    pass

class IncidentResponse(IncidentBase):
    number: str
    reopen_date: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True

class CommentBase(BaseModel):
    comment: str
    author: str
    type: CommentType

class CommentCreate(CommentBase):
    ticket_id: str

class CommentResponse(CommentBase):
    id: int
    ticket_id: str
    created_at: datetime
    
    class Config:
        orm_mode = True

class IssueCategoryBase(BaseModel):
    keywords: Optional[str] = None
    support_group: Optional[str] = None
    clarification_questions: Optional[str] = None

class IssueCategoryCreate(IssueCategoryBase):
    issue_category: str

class IssueCategoryResponse(IssueCategoryCreate):
    class Config:
        orm_mode = True

class KnowledgeArticleBase(BaseModel):
    title: str
    content: str
    tags: Optional[List[str]] = []

class KnowledgeArticleCreate(KnowledgeArticleBase):
    pass

class KnowledgeArticleResponse(KnowledgeArticleBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True

class UserBase(BaseModel):
    name: str
    email: EmailStr
    role: UserRole
    team: Optional[str] = None

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: int
    
    class Config:
        orm_mode = True

# Create database tables
Base.metadata.create_all(bind=engine)

# Include routers
app.include_router(incidents_router, prefix="/incidents", tags=["incidents"])
app.include_router(comments_router, prefix="/comments", tags=["comments"])
app.include_router(knowledge_router, prefix="/knowledge", tags=["knowledge"])
app.include_router(categories_router, prefix="/categories", tags=["categories"])
app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(chatbot_router, prefix="/chatbot", tags=["chatbot"])
app.include_router(issue_resolution_router,prefix="/issue-resolutions",tags=["issue_resolutions"])
app.include_router(employee_router,prefix="/employees",tags=["employees"])
app.include_router(classifier_router,prefix="/classifier",tags=["classifier"])

# API Endpoints

@app.get("/")
def read_root():
    return {"message": "IT Service Management API is running"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

# Incident endpoints
@app.post("/incidents/", response_model=IncidentResponse)
def create_incident(incident: IncidentCreate, db: Session = Depends(get_db)):
    db_incident = Incident(**incident.dict())
    db_incident.created_at = datetime.now()
    db_incident.updated_at = datetime.now()
    
    db.add(db_incident)
    try:
        db.commit()
        db.refresh(db_incident)
        return db_incident
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating incident: {str(e)}")

@app.get("/incidents/", response_model=List[IncidentResponse])
def read_incidents(
    skip: int = 0, 
    limit: int = 100, 
    state: Optional[str] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Incident)
    
    if state:
        query = query.filter(Incident.state == state)
    if priority:
        query = query.filter(Incident.priority == priority)
    
    incidents = query.offset(skip).limit(limit).all()
    return incidents

@app.get("/incidents/{incident_number}", response_model=IncidentResponse)
def read_incident(incident_number: str, db: Session = Depends(get_db)):
    db_incident = db.query(Incident).filter(Incident.number == incident_number).first()
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return db_incident

@app.put("/incidents/{incident_number}", response_model=IncidentResponse)
def update_incident(incident_number: str, incident: IncidentUpdate, db: Session = Depends(get_db)):
    db_incident = db.query(Incident).filter(Incident.number == incident_number).first()
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    update_data = incident.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.now()
    
    for key, value in update_data.items():
        setattr(db_incident, key, value)
    
    db.commit()
    db.refresh(db_incident)
    return db_incident

# Comment endpoints
@app.post("/comments/", response_model=CommentResponse)
def create_comment(comment: CommentCreate, db: Session = Depends(get_db)):
    # Verify that the incident exists
    incident = db.query(Incident).filter(Incident.number == comment.ticket_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    db_comment = Comment(**comment.dict())
    db.add(db_comment)
    try:
        db.commit()
        db.refresh(db_comment)
        return db_comment
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating comment: {str(e)}")

@app.get("/comments/", response_model=List[CommentResponse])
def read_comments(
    ticket_id: Optional[str] = None,
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    query = db.query(Comment)
    
    if ticket_id:
        query = query.filter(Comment.ticket_id == ticket_id)
    
    comments = query.offset(skip).limit(limit).all()
    return comments

# Knowledge Article endpoints
@app.post("/knowledge/", response_model=KnowledgeArticleResponse)
def create_knowledge_article(article: KnowledgeArticleCreate, db: Session = Depends(get_db)):
    db_article = KnowledgeArticle(**article.dict())
    db.add(db_article)
    try:
        db.commit()
        db.refresh(db_article)
        return db_article
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating knowledge article: {str(e)}")

@app.get("/knowledge/", response_model=List[KnowledgeArticleResponse])
def read_knowledge_articles(
    skip: int = 0, 
    limit: int = 100,
    tag: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(KnowledgeArticle)
    
    if tag:
        query = query.filter(KnowledgeArticle.tags.contains([tag]))
    
    articles = query.offset(skip).limit(limit).all()
    return articles

@app.get("/knowledge/{article_id}", response_model=KnowledgeArticleResponse)
def read_knowledge_article(article_id: int, db: Session = Depends(get_db)):
    db_article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if db_article is None:
        raise HTTPException(status_code=404, detail="Knowledge article not found")
    return db_article

# Issue Categorization endpoints
@app.post("/categories/", response_model=IssueCategoryResponse)
def create_issue_category(category: IssueCategoryCreate, db: Session = Depends(get_db)):
    db_category = IssueCategory(**category.dict())
    db.add(db_category)
    try:
        db.commit()
        db.refresh(db_category)
        return db_category
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating issue category: {str(e)}")

@app.get("/categories/", response_model=List[IssueCategoryResponse])
def read_issue_categories(db: Session = Depends(get_db)):
    categories = db.query(IssueCategory).all()
    return categories

# User endpoints
@app.post("/users/", response_model=UserResponse)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = User(**user.dict())
    db.add(db_user)
    try:
        db.commit()
        db.refresh(db_user)
        return db_user
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating user: {str(e)}")

@app.get("/users/", response_model=List[UserResponse])
def read_users(
    skip: int = 0, 
    limit: int = 100,
    role: Optional[UserRole] = None,
    db: Session = Depends(get_db)
):
    query = db.query(User)
    
    if role:
        query = query.filter(User.role == role)
    
    users = query.offset(skip).limit(limit).all()
    return users

@app.get("/users/{user_id}", response_model=UserResponse)
def read_user(user_id: int, db: Session = Depends(get_db)):
    
    db_user = db.query(User).filter(User.id == user_id).first()
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user

#Delete the below code
@app.get("/db-test")
def test_db_connection(db: Session = Depends(get_db)):
    try:
        # Execute a simple query using SQLAlchemy
        result = db.execute(text("SELECT version();")).fetchone()
        return {
            "status": "success",
            "message": "Database connection successful",
            "version": result[0]
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Database connection failed: {str(e)}"
        }

# Add startup and shutdown events
@app.on_event("startup")
async def startup():
    print("FastAPI application starting up...")
    try:
        # Create engine using environment variables
        DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:itmsdev123@localhost/itmsdev")
        engine = create_engine(DATABASE_URL)
        
        # Test connection by executing a simple query
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            connection.commit()
        
        print("Database connection was successful!")
    except Exception as e:
        print(f"Database connection failed: {str(e)}")

@app.on_event("shutdown")
async def shutdown():
    print("FastAPI application shutting down...")


# Run the application with uvicorn if this file is executed directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)