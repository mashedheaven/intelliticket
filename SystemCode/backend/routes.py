# API endpoints
# routes.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

# Local imports
from ticket_model import (
    Ticket, TicketCreate, TicketUpdate, TicketResponse, 
    TicketFeedback, TicketStatus, TicketPriority, TicketCategory
)
from main import get_db
from utils import get_logger

# Initialize router
router = APIRouter()
logger = get_logger(__name__)

# Placeholder for classifier
def classify_ticket(title: str, description: str) -> TicketCategory:
    """
    This is a placeholder for the ML classifier that would determine
    the category of a ticket based on its content.
    """
    logger.info(f"Classifying ticket: {title}")
    return TicketCategory.SOFTWARE

# Placeholder for priority setter
def determine_priority(title: str, description: str) -> TicketPriority:
    """
    This is a placeholder for the component that would determine
    the priority of a ticket based on its content.
    """
    logger.info(f"Determining priority for ticket: {title}")
    return TicketPriority.MEDIUM

# Placeholder for sentiment analysis
def analyze_sentiment(text: str) -> float:
    """
    This is a placeholder for the sentiment analysis component
    that would determine the sentiment score of a text.
    """
    logger.info(f"Analyzing sentiment for text of length {len(text)}")
    return 0.0

@router.post("/tickets/", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(ticket: TicketCreate, db: Session = Depends(get_db)):
    """Create a new support ticket"""
    logger.info(f"Creating new ticket: {ticket.title}")
    
    # Determine category using classifier if not provided
    if not ticket.category:
        category = classify_ticket(ticket.title, ticket.description)
        ticket_category = category.value
    else:
        ticket_category = ticket.category.value
    
    # Determine priority if not provided
    if not ticket.priority:
        priority = determine_priority(ticket.title, ticket.description)
        ticket_priority = priority.value
    else:
        ticket_priority = ticket.priority.value
    
    # Analyze sentiment
    sentiment_score = analyze_sentiment(ticket.description)
    
    # Create DB model instance
    db_ticket = Ticket(
        title=ticket.title,
        description=ticket.description,
        category=ticket_category,
        priority=ticket_priority,
        created_by=ticket.created_by,
        sentiment_score=sentiment_score
    )
    
    # Save to database
    db.add(db_ticket)
    db.commit()
    db.refresh(db_ticket)
    
    logger.info(f"Ticket created with ID: {db_ticket.id}")
    return db_ticket

@router.get("/tickets/", response_model=List[TicketResponse])
async def get_tickets(
    skip: int = 0, 
    limit: int = 100,
    status: Optional[TicketStatus] = None,
    category: Optional[TicketCategory] = None,
    priority: Optional[TicketPriority] = None,
    created_by: Optional[str] = None,
    assigned_to: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get a list of tickets with optional filtering"""
    logger.info(f"Fetching tickets with filters: status={status}, category={category}, priority={priority}")
    
    # Start with base query
    query = db.query(Ticket)
    
    # Apply filters if provided
    if status:
        query = query.filter(Ticket.status == status.value)
    if category:
        query = query.filter(Ticket.category == category.value)
    if priority:
        query = query.filter(Ticket.priority == priority.value)
    if created_by:
        query = query.filter(Ticket.created_by == created_by)
    if assigned_to:
        query = query.filter(Ticket.assigned_to == assigned_to)
    
    # Apply pagination
    tickets = query.offset(skip).limit(limit).all()
    
    logger.info(f"Found {len(tickets)} tickets matching criteria")
    return tickets

@router.get("/tickets/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """Get a specific ticket by ID"""
    logger.info(f"Fetching ticket with ID: {ticket_id}")
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        logger.warning(f"Ticket not found with ID: {ticket_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket with ID {ticket_id} not found"
        )
    
    return ticket

@router.put("/tickets/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: int, 
    ticket_update: TicketUpdate, 
    db: Session = Depends(get_db)
):
    """Update an existing ticket"""
    logger.info(f"Updating ticket with ID: {ticket_id}")
    
    # Fetch the ticket
    db_ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not db_ticket:
        logger.warning(f"Ticket not found with ID: {ticket_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket with ID {ticket_id} not found"
        )
    
    # Update ticket fields if provided in the request
    ticket_data = ticket_update.dict(exclude_unset=True)
    
    # Handle enum conversions
    if "status" in ticket_data and ticket_data["status"]:
        ticket_data["status"] = ticket_data["status"].value
        # If status is being set to resolved, also set resolved_at
        if ticket_data["status"] == TicketStatus.RESOLVED.value:
            ticket_data["resolved_at"] = datetime.now()
    
    if "priority" in ticket_data and ticket_data["priority"]:
        ticket_data["priority"] = ticket_data["priority"].value
    
    if "category" in ticket_data and ticket_data["category"]:
        ticket_data["category"] = ticket_data["category"].value
    
    # Update the ticket object
    for key, value in ticket_data.items():
        setattr(db_ticket, key, value)
    
    # Commit changes to database
    db.commit()
    db.refresh(db_ticket)
    
    logger.info(f"Ticket {ticket_id} updated successfully")
    return db_ticket

@router.delete("/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """Delete a ticket"""
    logger.info(f"Deleting ticket with ID: {ticket_id}")
    
    # Check if ticket exists
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        logger.warning(f"Ticket not found with ID: {ticket_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket with ID {ticket_id} not found"
        )
    
    # Delete the ticket
    db.delete(ticket)
    db.commit()
    
    logger.info(f"Ticket {ticket_id} deleted successfully")
    return None

@router.post("/tickets/{ticket_id}/feedback", response_model=TicketResponse)
async def submit_feedback(
    ticket_id: int,
    feedback: TicketFeedback,
    db: Session = Depends(get_db)
):
    """Submit feedback for a resolved ticket"""
    logger.info(f"Submitting feedback for ticket ID: {ticket_id}")
    
    # Fetch the ticket
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        logger.warning(f"Ticket not found with ID: {ticket_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket with ID {ticket_id} not found"
        )
    
    # Check if ticket is in a state where feedback can be provided
    if ticket.status not in [TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value]:
        logger.warning(f"Cannot submit feedback for ticket {ticket_id} with status {ticket.status}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feedback can only be provided for resolved or closed tickets"
        )
    
    # Update the ticket with feedback
    ticket.feedback = feedback.feedback
    ticket.satisfaction_rating = feedback.satisfaction_rating
    
    # Commit changes
    db.commit()
    db.refresh(ticket)
    
    logger.info(f"Feedback submitted for ticket {ticket_id}")
    return ticket
