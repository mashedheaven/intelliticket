# app/utils/incident_utils.py
from datetime import datetime, timedelta
from sqlalchemy import BigInteger, cast, extract, func, select
from sqlalchemy.orm import Session
from app.models.incident import Incident

# Solved tickets, and every ticket that nobody has to work on any more
RESOLVED_STATES = ["Resolved", "Closed"]
FINISHED_STATES = RESOLVED_STATES + ["Cancelled"]

# Any fixed number works, as long as everything that adds tickets uses this one
TICKET_NUMBER_LOCK = 1001

def lock_ticket_numbers(db: Session):
    """
    Make everything else that adds tickets wait until the caller commits or rolls back.
    """
    db.execute(select(func.pg_advisory_xact_lock(TICKET_NUMBER_LOCK)))

def next_incident_number(db: Session):
    """
    Return the next free ticket number, such as INC2225144.

    Takes the lock above first. Tickets created at the same moment wait their turn, instead
    of all reading the same highest number.
    """
    lock_ticket_numbers(db)
    max_number = (
        db.query(func.max(cast(func.substr(Incident.number, 4), BigInteger)))
        .filter(Incident.number.regexp_match("^INC[0-9]+$"))  # leaves out numbers like INC-TEST
        .scalar()
    )
    return f"INC{str((max_number or 0) + 1).zfill(7)}"

def get_average_resolution_time(db: Session, days: int = 30):
    """
    Return the average number of hours it took to solve the tickets resolved in the past X days.
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    seconds = extract("epoch", Incident.resolution_date_time) - extract("epoch", Incident.created_at)
    average = db.query(func.avg(seconds)).filter(
        Incident.state.in_(RESOLVED_STATES),
        Incident.resolution_date_time >= cutoff_date,
        # Imported tickets can carry the day of the import as their creation date
        Incident.resolution_date_time >= Incident.created_at,
    ).scalar()
    return None if average is None else float(average) / 3600
