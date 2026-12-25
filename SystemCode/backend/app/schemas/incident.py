from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class IncidentBase(BaseModel):
    priority: Optional[str] = None
    state: Optional[str] = None
    short_description: Optional[str] = None
    task_type: Optional[str] = None
    tower: Optional[str] = None
    description: Optional[str] = None
    configuration_item: Optional[str] = None
    impact: Optional[str] = None
    root_cause: Optional[str] = None
    urgency: Optional[str] = None
    severity: Optional[str] = None
    business_impact: Optional[str] = None
    resolution_codes: Optional[str] = None
    resolution_notes: Optional[str] = None
    ci_root_cause: Optional[str] = None
    comments_work_notes: Optional[str] = None
    classified_category: Optional[str] = None
    classified_sub_category: Optional[str] = None  # Added this field
    resolution_date_time: Optional[datetime] = None 

    # New requester details fields
    requester_employee_id: Optional[str] = None
    requester_name: Optional[str] = None
    requester_email: Optional[str] = None
    requester_phone: Optional[str] = None
    
    # New assigned-to details fields
    assigned_to_employee_id: Optional[str] = None
    assigned_to_name: Optional[str] = None
    assigned_to_email: Optional[str] = None

class IncidentInput(IncidentBase):
    """
    What callers can send. The limits are the sizes of the database columns.
    """
    priority: Optional[str] = Field(None, max_length=20)
    state: Optional[str] = Field(None, max_length=20)
    task_type: Optional[str] = Field(None, max_length=20)
    tower: Optional[str] = Field(None, max_length=50)
    configuration_item: Optional[str] = Field(None, max_length=100)
    impact: Optional[str] = Field(None, max_length=100)
    root_cause: Optional[str] = Field(None, max_length=100)
    urgency: Optional[str] = Field(None, max_length=20)
    severity: Optional[str] = Field(None, max_length=20)
    resolution_codes: Optional[str] = Field(None, max_length=100)
    ci_root_cause: Optional[str] = Field(None, max_length=100)
    requester_employee_id: Optional[str] = Field(None, max_length=20)
    requester_phone: Optional[str] = Field(None, max_length=20)
    assigned_to_employee_id: Optional[str] = Field(None, max_length=20)

class IncidentCreate(IncidentInput):
    # Tickets from another system bring their own number and dates. Without them, the API fills them in.
    number: Optional[str] = Field(None, max_length=20)
    reopen_date: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class IncidentUpdate(IncidentInput):
    pass

class IncidentResolve(BaseModel):
    resolution_notes: Optional[str] = None
    resolution_codes: Optional[str] = Field(None, max_length=100)

class IncidentResponse(IncidentBase):
    number: str
    reopen_date: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
