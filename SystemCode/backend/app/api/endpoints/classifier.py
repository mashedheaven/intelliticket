from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func
from sqlalchemy.orm import Session
from datetime import datetime
from threading import Lock
import logging

from app.database import get_db
from app.models.incident import Incident
from app.models.employee import Employee
from app.schemas.incident import IncidentCreate, IncidentResponse
from app.utils.incident_utils import FINISHED_STATES, next_incident_number
from classifier.prediction_utils import get_category_subcategory_resolutions
from classifier.ticket_assignment import BANDS, assign_agent_to_ticket

# Configure logging (this can be placed at the top of your main app as well)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Only one router instance should be used for all endpoints
router = APIRouter()

# The model works on one description at a time
model_lock = Lock()

# Define request and response models
class ClassificationRequest(BaseModel):
    description: str
    
class ClassificationResponse(BaseModel):
    category: str
    subCategory: str
    resolutions: List[str]

@router.post("/getCategorySubCategoryResolution", response_model=ClassificationResponse)
def classify_issue(request: ClassificationRequest):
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
        with model_lock:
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


class TicketAssignmentRequest(BaseModel):
    text: str
    label: Optional[str] = None
    sublabel: Optional[str] = None  # subcategory input
    Action: Optional[str] = None
    user_email: EmailStr
    # The limits are the sizes of the database columns
    impact: str = Field(max_length=100)
    urgency: str = Field(max_length=20)
    severity: str = Field(max_length=20)
    state: Optional[str] = Field("Pending", max_length=20)  # allow state as input, default "Pending"

class IncidentResponseWithSubCategory(IncidentResponse):
    classified_sub_category: Optional[str] = None  # Ensure it's in the response

def read_staff(db: Session):
    """
    Everyone in the employee table, in the form the assignment rules work with.
    """
    staff = []
    for person in db.query(Employee).order_by(Employee.employee_id):
        band, department = person.band, person.department
        if person.designation in BANDS:
            # Many supplied records have the department in the band column and the band in the designation column
            band, department = person.designation, person.band
        staff.append({"Employee ID": person.employee_id, "Name": person.name, "Email": person.email,
                      "Band": band, "Department": department, "Status": person.status})
    return staff

def find_employee(db: Session, email: str):
    return db.query(Employee).filter(func.lower(Employee.email) == email.lower()).first()

@router.post("/assign-and-create-ticket", response_model=IncidentResponseWithSubCategory)
def assign_and_create_ticket(
    ticket: TicketAssignmentRequest,
    db: Session = Depends(get_db)
):
    """
    Integrate decision engine: assign agent and create ticket in one call.
    """
    # 1. Take the ticket number first. Its lock makes simultaneous tickets wait for each other,
    #    so they don't all go to the agent who had the fewest open tickets a moment ago.
    number = next_incident_number(db)

    # 2. Call the decision engine, telling it who works here and how busy each agent is
    assignee = func.lower(Incident.assigned_to_email)
    open_tickets = dict(
        db.query(assignee, func.count())
        .filter(assignee.isnot(None), Incident.state.notin_(FINISHED_STATES))
        .group_by(assignee)
        .all()
    )
    assignment = assign_agent_to_ticket(ticket.dict(), open_tickets=open_tickets, staff=read_staff(db))
    if not assignment or not assignment.get("assigned_to"):
        raise HTTPException(status_code=500, detail="Decision engine did not return an assigned agent.")

    # 3. Look up the agent and the requester in the employee table
    agent = find_employee(db, assignment["assigned_to"])
    requester = find_employee(db, ticket.user_email)

    # 4. Prepare incident creation data, using sublabel as subcategory and state from input
    now = datetime.now()
    incident_data = IncidentCreate(
        number=number,
        created_at=now,
        updated_at=now,
        short_description=ticket.text[:100],
        description=ticket.text,
        state=ticket.state or "Pending",  # Use state from input, default to Pending
        priority=assignment.get("priority") or "Medium",
        classified_category=assignment.get("label"),
        classified_sub_category=ticket.sublabel,  # Use sublabel from input
        resolution_notes=assignment.get("Action"),
        requester_employee_id=requester.employee_id if requester else None,
        requester_name=requester.name if requester else None,
        requester_email=ticket.user_email,
        requester_phone=requester.phone if requester else None,
        impact=ticket.impact,
        urgency=ticket.urgency,
        severity=ticket.severity,
        assigned_to_employee_id=agent.employee_id if agent else None,
        assigned_to_name=agent.name if agent else None,
        assigned_to_email=assignment["assigned_to"],
    )

    db_incident = Incident(**incident_data.dict())
    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)

    # Ensure subcategory is included in the response
    response_data = IncidentResponseWithSubCategory.from_orm(db_incident)
    response_data.classified_sub_category = ticket.sublabel
    return response_data
