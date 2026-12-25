from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.models.knowledge import KnowledgeArticle
from app.schemas.knowledge import KnowledgeArticleCreate, KnowledgeArticleResponse, KnowledgeArticleUpdate
from app.database import get_db
from datetime import datetime
from sqlalchemy import or_, func

router = APIRouter()

@router.post("/", response_model=KnowledgeArticleResponse)
def create_knowledge_article(article: KnowledgeArticleCreate, db: Session = Depends(get_db)):
    db_article = KnowledgeArticle(
        title=article.title,
        content=article.content,
        tags=article.tags,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    
    db.add(db_article)
    db.commit()
    db.refresh(db_article)
    return db_article

@router.get("/", response_model=List[KnowledgeArticleResponse])
def read_knowledge_articles(
    search: Optional[str] = None,
    tag: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=0),
    db: Session = Depends(get_db)
):
    query = db.query(KnowledgeArticle)
    
    if search:
        query = query.filter(
            or_(
                KnowledgeArticle.title.ilike(f"%{search}%"),
                KnowledgeArticle.content.ilike(f"%{search}%")
            )
        )
    
    if tag:
        query = query.filter(KnowledgeArticle.tags.contains([tag]))
    
    articles = query.order_by(KnowledgeArticle.updated_at.desc(), KnowledgeArticle.id.desc()).offset(skip).limit(limit).all()
    return articles

@router.get("/search", response_model=List[KnowledgeArticleResponse], include_in_schema=False)
@router.get("/search/", response_model=List[KnowledgeArticleResponse])
def search_knowledge_articles(
    query: str,
    limit: int = Query(10, ge=0),
    db: Session = Depends(get_db)
):
    """
    Search knowledge articles by keywords in title and content
    """
    articles = db.query(KnowledgeArticle).filter(
        or_(
            KnowledgeArticle.title.ilike(f"%{query}%"),
            KnowledgeArticle.content.ilike(f"%{query}%")
        )
    ).order_by(KnowledgeArticle.updated_at.desc(), KnowledgeArticle.id.desc()).limit(limit).all()
    
    return articles

@router.get("/{article_id}", response_model=KnowledgeArticleResponse)
def read_knowledge_article(article_id: int, db: Session = Depends(get_db)):
    db_article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if db_article is None:
        raise HTTPException(status_code=404, detail="Knowledge article not found")
    return db_article

@router.put("/{article_id}", response_model=KnowledgeArticleResponse)
def update_knowledge_article(
    article_id: int, 
    article: KnowledgeArticleUpdate, 
    db: Session = Depends(get_db)
):
    db_article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if db_article is None:
        raise HTTPException(status_code=404, detail="Knowledge article not found")
    
    update_data = article.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.now()
    
    for key, value in update_data.items():
        setattr(db_article, key, value)
    
    db.commit()
    db.refresh(db_article)
    return db_article

@router.delete("/{article_id}")
def delete_knowledge_article(article_id: int, db: Session = Depends(get_db)):
    db_article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
    if db_article is None:
        raise HTTPException(status_code=404, detail="Knowledge article not found")
    
    db.delete(db_article)
    db.commit()
    return {"message": "Knowledge article deleted successfully"}
