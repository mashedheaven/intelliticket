# app/utils/incident_utils.py
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.incident import Incident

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
