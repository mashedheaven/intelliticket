from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.models.issue_category import IssueCategory
from app.schemas.issue_category import IssueCategoryCreate, IssueCategoryResponse, IssueCategoryUpdate
from app.database import get_db

router = APIRouter()

@router.post("/", response_model=IssueCategoryResponse)
def create_issue_category(category: IssueCategoryCreate, db: Session = Depends(get_db)):
    # Check if category already exists
    existing = db.query(IssueCategory).filter(IssueCategory.issue_category == category.issue_category).first()
    if existing:
        raise HTTPException(status_code=400, detail="Category already exists")
    
    db_category = IssueCategory(**category.dict())
    db.add(db_category)
    try:
        db.commit()
        db.refresh(db_category)
        return db_category
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating issue category: {str(e)}")

@router.get("/", response_model=List[IssueCategoryResponse])
def read_issue_categories(
    support_group: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(IssueCategory)
    
    if support_group:
        query = query.filter(IssueCategory.support_group == support_group)
    
    categories = query.all()
    return categories

@router.get("/{category_name}", response_model=IssueCategoryResponse)
def read_issue_category(category_name: str, db: Session = Depends(get_db)):
    db_category = db.query(IssueCategory).filter(IssueCategory.issue_category == category_name).first()
    if db_category is None:
        raise HTTPException(status_code=404, detail="Issue category not found")
    return db_category

@router.put("/{category_name}", response_model=IssueCategoryResponse)
def update_issue_category(
    category_name: str, 
    category: IssueCategoryUpdate, 
    db: Session = Depends(get_db)
):
    db_category = db.query(IssueCategory).filter(IssueCategory.issue_category == category_name).first()
    if db_category is None:
        raise HTTPException(status_code=404, detail="Issue category not found")
    
    update_data = category.dict(exclude_unset=True)
    
    for key, value in update_data.items():
        setattr(db_category, key, value)
    
    db.commit()
    db.refresh(db_category)
    return db_category

@router.delete("/{category_name}")
def delete_issue_category(category_name: str, db: Session = Depends(get_db)):
    db_category = db.query(IssueCategory).filter(IssueCategory.issue_category == category_name).first()
    if db_category is None:
        raise HTTPException(status_code=404, detail="Issue category not found")
    
    db.delete(db_category)
    db.commit()
    return {"message": "Issue category deleted successfully"}
