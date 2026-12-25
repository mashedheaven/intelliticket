# app/utils/incident_utils.py
from datetime import datetime, timedelta
from sqlalchemy import Integer, cast, func, select
from sqlalchemy.orm import Session
from app.models.incident import Incident

# Any fixed number works, as long as everything that hands out ticket numbers uses this one
TICKET_NUMBER_LOCK = 1001

def next_incident_number(db: Session):
    """
    Return the next free ticket number, such as INC2225144.

    Takes a database lock that lasts until the caller commits or rolls back. Tickets created
    at the same moment wait their turn, instead of all reading the same highest number.
    """
    db.execute(select(func.pg_advisory_xact_lock(TICKET_NUMBER_LOCK)))
    max_number = (
        db.query(func.max(cast(func.substr(Incident.number, 4), Integer)))
        .filter(Incident.number.like("INC%"))
        .scalar()
    )
    return f"INC{str((max_number or 0) + 1).zfill(7)}"

def get_average_resolution_time(db: Session, days: int = 30):
    """
    Calculate the average resolution time for incidents resolved in the past X days.
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # Get all incidents resolved in the specified time period
    resolved_incidents = db.query(Incident).filter(
        Incident.resolution_date_time.isnot(None),
        Incident.resolution_date_time >= cutoff_date
    ).all()
    
    if not resolved_incidents:
        return None
    
    # Calculate resolution time for each incident
    total_seconds = 0
    count = 0
    
    for incident in resolved_incidents:
        if incident.created_at and incident.resolution_date_time:
            resolution_time = incident.resolution_date_time - incident.created_at
            total_seconds += resolution_time.total_seconds()
            count += 1
    
    if count == 0:
        return None
    
    # Return average resolution time in hours
    return (total_seconds / count) / 3600
