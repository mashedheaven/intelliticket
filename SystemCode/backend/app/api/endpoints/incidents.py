from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Integer, cast, func
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models.incident import Incident
from app.models.employee import Employee
from app.schemas.incident import IncidentCreate, IncidentUpdate, IncidentResponse
from datetime import datetime, timedelta

router = APIRouter()

@router.get("/", response_model=List[IncidentResponse])
def read_incidents(
    skip: int = 0, 
    limit: int = 100, 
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
    
    incidents = query.offset(skip).limit(limit).all()
    return incidents

@router.get("/resolved/", response_model=List[IncidentResponse])
def read_resolved_incidents(
    skip: int = 0, 
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Retrieve only resolved incidents.
    """
    query = db.query(Incident).filter(Incident.resolution_date_time.isnot(None))
    incidents = query.offset(skip).limit(limit).all()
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
    # Validate employee IDs if provided
    if incident.requester_employee_id:
        requester = db.query(Employee).filter(Employee.employee_id == incident.requester_employee_id).first()
        if not requester:
            raise HTTPException(status_code=404, detail=f"Requester employee ID {incident.requester_employee_id} not found")
        if not incident.requester_name:
            incident.requester_name = requester.name
        if not incident.requester_email:
            incident.requester_email = requester.email
        if not incident.requester_phone and hasattr(requester, 'phone'):
            incident.requester_phone = requester.phone

    if incident.assigned_to_employee_id:
        assignee = db.query(Employee).filter(Employee.employee_id == incident.assigned_to_employee_id).first()
        if not assignee:
            raise HTTPException(status_code=404, detail=f"Assigned-to employee ID {incident.assigned_to_employee_id} not found")
        if not incident.assigned_to_name:
            incident.assigned_to_name = assignee.name
        if not incident.assigned_to_email:
            incident.assigned_to_email = assignee.email

    # --- NEW: Generate next incident number if not provided ---
    if not incident.number or incident.number.strip() == "":
        max_number = (
            db.query(func.max(cast(func.substr(Incident.number, 4), Integer)))
            .filter(Incident.number.like("INC%"))
            .scalar()
        )
        next_number = (max_number or 0) + 1
        incident_number = f"INC{str(next_number).zfill(7)}"
    else:
        incident_number = incident.number

    db_incident = Incident(**incident.dict(exclude_unset=True), number=incident_number)
    db_incident.created_at = datetime.now()
    db_incident.updated_at = datetime.now()

    # Automatically set resolution_date_time if incident is created with resolved status
    if db_incident.state in ["Resolved", "Closed"]:
        db_incident.resolution_date_time = datetime.now()

    db.add(db_incident)
    try:
        db.commit()
        db.refresh(db_incident)
        # Convert the SQLAlchemy model to a dictionary with all fields
        incident_data = {column.name: getattr(db_incident, column.name) 
                         for column in db_incident.__table__.columns}
        return incident_data
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Error creating incident: {str(e)}")


@router.put("/{incident_number}", response_model=IncidentResponse)
def update_incident(incident_number: str, incident: IncidentUpdate, db: Session = Depends(get_db)):
    """
    Update an existing incident.
    """
    db_incident = db.query(Incident).filter(Incident.number == incident_number).first()
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    # Validate employee IDs if provided
    if incident.requester_employee_id:
        requester = db.query(Employee).filter(Employee.employee_id == incident.requester_employee_id).first()
        if not requester:
            raise HTTPException(status_code=404, detail=f"Requester employee ID {incident.requester_employee_id} not found")
        
        # Auto-fill requester details if not provided
        if not incident.requester_name:
            incident.requester_name = requester.name
        if not incident.requester_email:
            incident.requester_email = requester.email
        if not incident.requester_phone and hasattr(requester, 'phone'):
            incident.requester_phone = requester.phone
    
    if incident.assigned_to_employee_id:
        assignee = db.query(Employee).filter(Employee.employee_id == incident.assigned_to_employee_id).first()
        if not assignee:
            raise HTTPException(status_code=404, detail=f"Assigned-to employee ID {incident.assigned_to_employee_id} not found")
        
        # Auto-fill assignee details if not provided
        if not incident.assigned_to_name:
            incident.assigned_to_name = assignee.name
        if not incident.assigned_to_email:
            incident.assigned_to_email = assignee.email
    update_data = incident.dict(exclude_unset=True)
    update_data["updated_at"] = datetime.now()
    
    # Logic to automatically set resolution_date_time when state changes to resolved/closed
    if "state" in update_data:
        # If changing to a resolved state
        if update_data["state"] in ["Resolved", "Closed"] and db_incident.state not in ["Resolved", "Closed"]:
            update_data["resolution_date_time"] = datetime.now()
        
        # If changing from resolved state back to open state
        elif db_incident.state in ["Resolved", "Closed"] and update_data["state"] not in ["Resolved", "Closed"]:
            update_data["resolution_date_time"] = None
    for key, value in update_data.items():
        setattr(db_incident, key, value)
    
    db.commit()
    db.refresh(db_incident)
    return db_incident

@router.put("/{incident_number}/resolve", response_model=IncidentResponse)
def resolve_incident(
    incident_number: str, 
    resolution_notes: Optional[str] = None,
    resolution_codes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Resolve an incident and set the resolution time.
    """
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
    days: int = 30,
    db: Session = Depends(get_db)
):
    """
    Get analytics on incident resolution times.
    """
    from app.utils.incident_utils import get_average_resolution_time
    
    avg_resolution_time = get_average_resolution_time(db, days)
    
    # Count resolved incidents in the time period
    cutoff_date = datetime.now() - timedelta(days=days)
    resolved_count = db.query(Incident).filter(
        Incident.resolution_date_time.isnot(None),
        Incident.resolution_date_time >= cutoff_date
    ).count()
    
    # Count unresolved incidents
    unresolved_count = db.query(Incident).filter(
        Incident.resolution_date_time.is_(None)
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
