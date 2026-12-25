from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.incident import Incident
from app.models.employee import Employee
from app.schemas.incident import IncidentCreate, IncidentResolve, IncidentUpdate, IncidentResponse
from app.utils.incident_utils import (
    FINISHED_STATES, RESOLVED_STATES, get_average_resolution_time, lock_ticket_numbers, next_incident_number
)
from datetime import datetime, timedelta

router = APIRouter()

def fill_in_employees(incident, db: Session):
    """
    Check the employee IDs on a ticket, and look up the names and contact details that weren't sent.
    """
    if incident.requester_employee_id:
        requester = db.query(Employee).filter(Employee.employee_id == incident.requester_employee_id).first()
        if not requester:
            raise HTTPException(status_code=404, detail=f"Requester employee ID {incident.requester_employee_id} not found")
        incident.requester_name = incident.requester_name or requester.name
        incident.requester_email = incident.requester_email or requester.email
        incident.requester_phone = incident.requester_phone or requester.phone

    if incident.assigned_to_employee_id:
        assignee = db.query(Employee).filter(Employee.employee_id == incident.assigned_to_employee_id).first()
        if not assignee:
            raise HTTPException(status_code=404, detail=f"Assigned-to employee ID {incident.assigned_to_employee_id} not found")
        incident.assigned_to_name = incident.assigned_to_name or assignee.name
        incident.assigned_to_email = incident.assigned_to_email or assignee.email

@router.get("/", response_model=List[IncidentResponse])
def read_incidents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=0),
    state: Optional[str] = None,
    priority: Optional[str] = None,
    requester_id: Optional[str] = None,
    assigned_to_id: Optional[str] = None,
    category: Optional[str] = None,
    sub_category: Optional[str] = None,  # Added subcategory filter
    resolved_after: Optional[datetime] = None,
    resolved_before: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    """
    Retrieve incidents with optional filtering by state, priority, category, and subcategory.
    """
    query = db.query(Incident)
    
    if state:
        query = query.filter(Incident.state == state)
    if priority:
        query = query.filter(Incident.priority == priority)
    if requester_id:
        query = query.filter(Incident.requester_employee_id == requester_id)
    if assigned_to_id:
        query = query.filter(Incident.assigned_to_employee_id == assigned_to_id)
    if category:
        query = query.filter(Incident.classified_category == category)
    if sub_category:
        query = query.filter(Incident.classified_sub_category == sub_category)
    
    # New filters for resolution_date_time
    if resolved_after:
        query = query.filter(Incident.resolution_date_time >= resolved_after)
    if resolved_before:
        query = query.filter(Incident.resolution_date_time <= resolved_before)
    
    # Without an order, the database may show a ticket on two pages and leave out another
    incidents = query.order_by(Incident.number).offset(skip).limit(limit).all()
    return incidents

@router.get("/resolved", response_model=List[IncidentResponse], include_in_schema=False)  # else "resolved" is taken for a number
@router.get("/resolved/", response_model=List[IncidentResponse])
def read_resolved_incidents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=0),
    db: Session = Depends(get_db)
):
    """
    Retrieve only resolved incidents.
    """
    # Going by the date would add open tickets, because many of those have one too
    query = db.query(Incident).filter(Incident.state.in_(RESOLVED_STATES))
    incidents = query.order_by(Incident.number).offset(skip).limit(limit).all()
    return incidents

@router.get("/{incident_number}", response_model=IncidentResponse)
def read_incident(incident_number: str, db: Session = Depends(get_db)):
    """
    Retrieve a specific incident by its number.
    """
    db_incident = db.query(Incident).filter(Incident.number == incident_number).first()
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return db_incident

@router.post("/", response_model=None)  # Remove the response_model restriction
def create_incident(incident: IncidentCreate, db: Session = Depends(get_db)):
    """
    Create a new incident and return all values of the created row. 
    If number is not provided, generate the next available number in format INC1234567.
    """
    fill_in_employees(incident, db)

    number = (incident.number or "").strip()
    if number:
        lock_ticket_numbers(db)  # so no new ticket is given this number in the meantime
        if db.query(Incident).filter(Incident.number == number).first():
            raise HTTPException(status_code=400, detail=f"Incident {number} already exists")
    else:
        number = next_incident_number(db)

    now = datetime.now()
    db_incident = Incident(**incident.dict(exclude={"number"}), number=number)
    db_incident.created_at = db_incident.created_at or now
    db_incident.updated_at = db_incident.updated_at or now

    # Automatically set resolution_date_time if incident is created with resolved status
    if db_incident.state in RESOLVED_STATES:
        db_incident.resolution_date_time = db_incident.resolution_date_time or now

    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)
    # Convert the SQLAlchemy model to a dictionary with all fields
    incident_data = {column.name: getattr(db_incident, column.name) 
                     for column in db_incident.__table__.columns}
    return incident_data


@router.put("/{incident_number}", response_model=IncidentResponse)
def update_incident(incident_number: str, incident: IncidentUpdate, db: Session = Depends(get_db)):
    """
    Update an existing incident.
    """
    db_incident = db.query(Incident).filter(Incident.number == incident_number).first()
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    fill_in_employees(incident, db)
    update_data = incident.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.now()
    
    # Logic to automatically set resolution_date_time when state changes to resolved/closed
    if "state" in update_data:
        # If changing to a resolved state
        if update_data["state"] in RESOLVED_STATES and db_incident.state not in RESOLVED_STATES:
            update_data["resolution_date_time"] = update_data.get("resolution_date_time") or datetime.now()
        
        # If changing from resolved state back to open state
        elif db_incident.state in RESOLVED_STATES and update_data["state"] not in RESOLVED_STATES:
            update_data["resolution_date_time"] = None
            update_data["reopen_date"] = datetime.now()
    for key, value in update_data.items():
        setattr(db_incident, key, value)
    
    db.commit()
    db.refresh(db_incident)
    return db_incident

@router.put("/{incident_number}/resolve", response_model=IncidentResponse)
def resolve_incident(
    incident_number: str, 
    resolution_notes: Optional[str] = None,
    resolution_codes: Optional[str] = Query(None, max_length=100),
    details: Optional[IncidentResolve] = None,
    db: Session = Depends(get_db)
):
    """
    Resolve an incident and set the resolution time.
    The notes and codes can be sent in the address or as a JSON body.
    """
    if details:
        resolution_notes = resolution_notes or details.resolution_notes
        resolution_codes = resolution_codes or details.resolution_codes

    db_incident = db.query(Incident).filter(Incident.number == incident_number).first()
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    # Update incident
    db_incident.state = "Resolved"
    db_incident.resolution_date_time = datetime.now()
    db_incident.updated_at = datetime.now()
    
    if resolution_notes:
        db_incident.resolution_notes = resolution_notes
    
    if resolution_codes:
        db_incident.resolution_codes = resolution_codes
    
    db.commit()
    db.refresh(db_incident)
    return db_incident

@router.get("/analytics/resolution-time", response_model=dict)
def get_resolution_time_analytics(
    days: int = Query(30, ge=0, le=36500),
    db: Session = Depends(get_db)
):
    """
    Get analytics on incident resolution times.
    """
    avg_resolution_time = get_average_resolution_time(db, days)
    
    # Count resolved incidents in the time period
    cutoff_date = datetime.now() - timedelta(days=days)
    resolved_count = db.query(Incident).filter(
        Incident.state.in_(RESOLVED_STATES),
        Incident.resolution_date_time >= cutoff_date
    ).count()
    
    # Count unresolved incidents
    unresolved_count = db.query(Incident).filter(
        or_(Incident.state.is_(None), Incident.state.notin_(FINISHED_STATES))
    ).count()
    
    return {
        "average_resolution_time_hours": avg_resolution_time,
        "resolved_incidents_count": resolved_count,
        "unresolved_incidents_count": unresolved_count,
        "period_days": days
    }


@router.delete("/{incident_number}", response_model=IncidentResponse)
def delete_incident(incident_number: str, db: Session = Depends(get_db)):
    """
    Delete an incident.
    """
    db_incident = db.query(Incident).filter(Incident.number == incident_number).first()
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    
    db.delete(db_incident)
    db.commit()
    return db_incident
