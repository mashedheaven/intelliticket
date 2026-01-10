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

class IncidentCreate(IncidentBase):
    number: Optional[str] = None #str = Field(..., description="Unique identifier for the incident")

class IncidentUpdate(IncidentBase):
    pass

class IncidentResponse(IncidentBase):
    number: str
    reopen_date: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        orm_mode = True
        from_attributes = True
