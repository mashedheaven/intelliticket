from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.issue_resolution import IssueResolution
from app.schemas.issue_resolution import (
    IssueResolutionCreate, 
    IssueResolutionUpdate,
    IssueResolutionResponse
)

router = APIRouter()

@router.post(
    "/", 
    response_model=IssueResolutionResponse,
    status_code=status.HTTP_201_CREATED
)
def create_resolution(
    resolution: IssueResolutionCreate, 
    db: Session = Depends(get_db)
):
    # Check for existing resolution
    existing = db.query(IssueResolution).filter(
        IssueResolution.issue_category == resolution.issue_category,
        IssueResolution.issue_sub_category == resolution.issue_sub_category,
        IssueResolution.possible_fix == resolution.possible_fix
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resolution already exists"
        )
    
    db_resolution = IssueResolution(**resolution.dict())
    db.add(db_resolution)
    db.commit()
    db.refresh(db_resolution)
    return db_resolution

@router.get("/", response_model=List[IssueResolutionResponse])
def read_resolutions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=0),
    category: Optional[str] = None,
    subcategory: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(IssueResolution)
    
    if category:
        query = query.filter(IssueResolution.issue_category == category)
    if subcategory:
        query = query.filter(IssueResolution.issue_sub_category == subcategory)
    
    return query.order_by(IssueResolution.id).offset(skip).limit(limit).all()

@router.get("/{resolution_id}", response_model=IssueResolutionResponse)
def read_resolution(resolution_id: int, db: Session = Depends(get_db)):
    resolution = db.query(IssueResolution).get(resolution_id)
    if not resolution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resolution not found"
        )
    return resolution

@router.put("/{resolution_id}", response_model=IssueResolutionResponse)
def update_resolution(
    resolution_id: int, 
    resolution: IssueResolutionUpdate,
    db: Session = Depends(get_db)
):
    db_resolution = db.query(IssueResolution).get(resolution_id)
    if not db_resolution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resolution not found"
        )
    
    # Check for existing combination
    existing = db.query(IssueResolution).filter(
        IssueResolution.issue_category == resolution.issue_category,
        IssueResolution.issue_sub_category == resolution.issue_sub_category,
        IssueResolution.possible_fix == resolution.possible_fix,
        IssueResolution.id != resolution_id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resolution combination already exists"
        )
    
    for key, value in resolution.dict().items():
        setattr(db_resolution, key, value)
    
    db.commit()
    db.refresh(db_resolution)
    return db_resolution

@router.delete("/{resolution_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resolution(resolution_id: int, db: Session = Depends(get_db)):
    resolution = db.query(IssueResolution).get(resolution_id)
    if not resolution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resolution not found"
        )
    
    db.delete(resolution)
    db.commit()
    return {"detail": "Delete successful"}
