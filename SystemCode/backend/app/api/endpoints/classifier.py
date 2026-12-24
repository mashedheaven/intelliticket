from fastapi import APIRouter, HTTPException, Body, Depends
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, EmailStr
from sqlalchemy import Integer, cast, func
from sqlalchemy.orm import Session
from datetime import datetime
import sys
import os
import logging

# Configure logging (this can be placed at the top of your main app as well)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Add the classifier directory to the path
# Adjust this path based on your actual project structure
sys.path.append(os.path.join(os.path.dirname(__file__), '../../classifier'))

# Import the classifier function
try:
    from classifier.prediction_utils import get_category_subcategory_resolutions
except ImportError as e:
    # Handle import error for better debugging
    print(f"Error importing classifier module: {e}")
    raise ImportError("Failed to import classifier module. Check the path and module name.")

# Only one router instance should be used for all endpoints
router = APIRouter()

# Tickets in these states no longer count towards an agent's workload
FINISHED_STATES = ["Closed", "Resolved", "Cancelled"]

# Define request and response models
class ClassificationRequest(BaseModel):
    description: str
    
class ClassificationResponse(BaseModel):
    category: str
    subCategory: str
    resolutions: List[str]

@router.post("/getCategorySubCategoryResolution", response_model=ClassificationResponse)
async def classify_issue(request: ClassificationRequest):
    """
    Classifies user issue and returns category, subcategory, and possible resolutions.
    
    This endpoint accepts an issue description and uses a machine learning classifier
    to determine the most appropriate category, subcategory, and a list of potential
    resolutions. The frontend chatbot will present these resolutions one at a time.
    
    Args:
        request: A JSON object containing the issue description
        
    Returns:
        A JSON object with category, subCategory, and a list of resolutions
    """
    try:
        # Get the issue description from the request
        issue_description = request.description
        
        # Call the classifier function
        classification_result = get_category_subcategory_resolutions(issue_description)
        
        # Return the classification result
        return classification_result
    
    except Exception as e:
        # Log the error
        print(f"Classification error: {str(e)}")
        
        # Return a helpful error message
        raise HTTPException(
            status_code=500,
            detail=f"Failed to classify issue: {str(e)}"
        )


from app.database import get_db
from app.models.incident import Incident
from app.models.employee import Employee
from app.schemas.incident import IncidentCreate, IncidentResponse
from classifier.ticket_assignment import assign_agent_to_ticket


class TicketAssignmentRequest(BaseModel):
    text: str
    label: Optional[str] = None
    sublabel: Optional[str] = None  # subcategory input
    Action: Optional[str] = None
    user_email: EmailStr
    impact: str
    urgency: str
    severity: str
    state: Optional[str] = "Pending"  # allow state as input, default "Pending"

class IncidentResponseWithSubCategory(IncidentResponse):
    classified_sub_category: Optional[str] = None  # Ensure it's in the response

@router.post("/assign-and-create-ticket", response_model=IncidentResponseWithSubCategory)
def assign_and_create_ticket(
    ticket: TicketAssignmentRequest,
    db: Session = Depends(get_db)
):
    """
    Integrate decision engine: assign agent and create ticket in one call.
    """
    # 1. Call the decision engine, telling it how busy each agent is
    assignee = func.lower(Incident.assigned_to_email)
    open_tickets = dict(
        db.query(assignee, func.count())
        .filter(assignee.isnot(None), Incident.state.notin_(FINISHED_STATES))
        .group_by(assignee)
        .all()
    )
    assignment = assign_agent_to_ticket(ticket.dict(), open_tickets=open_tickets)
    if not assignment or not assignment.get("assigned_to"):
        raise HTTPException(status_code=500, detail="Decision engine did not return an assigned agent.")

    # 2. Lookup agent name in employees table
    agent_email = assignment["assigned_to"]
    agent = db.query(Employee).filter(Employee.email == agent_email).first()
    agent_name = agent.name if agent else None

    # 3. Generate next incident number (if not using DB trigger)
    max_number = (
        db.query(func.max(cast(func.substr(Incident.number, 4), Integer)))
        .filter(Incident.number.like("INC%"))
        .scalar()
    )
    next_number = (max_number or 0) + 1
    incident_number = f"INC{str(next_number).zfill(7)}"

    # 4. Prepare incident creation data, using sublabel as subcategory and state from input
    incident_data = IncidentCreate(
        number=incident_number,
        short_description=ticket.text[:100],
        description=ticket.text,
        state=ticket.state or "Pending",  # Use state from input, default to Pending
        priority=assignment.get("priority", "Medium"),
        classified_category=assignment.get("label"),
        classified_sub_category=ticket.sublabel,  # Use sublabel from input
        resolution_notes=assignment.get("Action"),
        requester_email=ticket.user_email,
        impact=ticket.impact,
        urgency=ticket.urgency,
        severity=ticket.severity,
        assigned_to_email=agent_email,
        assigned_to_name=agent_name,
        created_at=datetime.now(),
        updated_at=datetime.now()
    )

    db_incident = Incident(**incident_data.dict())
    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)

    # Ensure subcategory is included in the response
    response_data = IncidentResponseWithSubCategory.from_orm(db_incident)
    response_data.classified_sub_category = ticket.sublabel
    return response_data