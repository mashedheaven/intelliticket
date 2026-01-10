from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.models.comment import Comment
from app.models.incident import Incident
from app.schemas.comment import CommentCreate, CommentResponse
from app.database import get_db
from datetime import datetime

router = APIRouter()

@router.post("/", response_model=CommentResponse)
def create_comment(comment: CommentCreate, db: Session = Depends(get_db)):
    # Verify that the incident exists
    incident = db.query(Incident).filter(Incident.number == comment.ticket_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    db_comment = Comment(**comment.dict())
    db_comment.created_at = datetime.now()
    
    db.add(db_comment)
    try:
        db.commit()
        db.refresh(db_comment)
        return db_comment
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating comment: {str(e)}")

@router.get("/", response_model=List[CommentResponse])
def read_comments(
    ticket_id: Optional[str] = None,
    author: Optional[str] = None,
    comment_type: Optional[str] = None,
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    query = db.query(Comment)
    
    if ticket_id:
        query = query.filter(Comment.ticket_id == ticket_id)
    if author:
        query = query.filter(Comment.author == author)
    if comment_type:
        query = query.filter(Comment.type == comment_type)
    
    comments = query.order_by(Comment.created_at.desc()).offset(skip).limit(limit).all()
    return comments

@router.get("/{comment_id}", response_model=CommentResponse)
def read_comment(comment_id: int, db: Session = Depends(get_db)):
    db_comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if db_comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")
    return db_comment

@router.delete("/{comment_id}")
def delete_comment(comment_id: int, db: Session = Depends(get_db)):
    db_comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if db_comment is None:
        raise HTTPException(status_code=404, detail="Comment not found")
    
    db.delete(db_comment)
    db.commit()
    return {"message": "Comment deleted successfully"}
