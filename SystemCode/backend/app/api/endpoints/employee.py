from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from datetime import date
from app.database import get_db
from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeResponse

router = APIRouter()

@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(employee: EmployeeCreate, db: Session = Depends(get_db)):
    """
    Create a new employee record.
    """
    # Check if employee with the same employee_id or email already exists
    existing_employee = db.query(Employee).filter(
        (Employee.employee_id == employee.employee_id) | 
        (Employee.email == employee.email)
    ).first()
    
    if existing_employee:
        if existing_employee.employee_id == employee.employee_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Employee with ID {employee.employee_id} already exists"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email {employee.email} already in use"
            )
    
    db_employee = Employee(**employee.dict())
    db.add(db_employee)
    
    try:
        db.commit()
        db.refresh(db_employee)
        return db_employee
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating employee: {str(e)}"
        )

@router.get("/", response_model=List[EmployeeResponse])
def read_employees(
    skip: int = 0, 
    limit: int = 100, 
    department: Optional[str] = None,
    status: Optional[str] = None,
    band: Optional[str] = None,
    name: Optional[str] = None,
    email: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Retrieve employees with optional filtering by department, status, band, name, and email.
    """
    try:
        query = db.query(Employee)
        
        if department:
            query = query.filter(Employee.department == department)
        if status:
            query = query.filter(Employee.status == status)
        if band:
            query = query.filter(Employee.band == band)
        if name:
            query = query.filter(Employee.name.ilike(f"%{name}%"))
        if email:
            query = query.filter(Employee.email.ilike(f"%{email}%"))
        
        employees = query.offset(skip).limit(limit).all()
        return employees
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving employees: {str(e)}"
        )

@router.get("/{employee_id}", response_model=EmployeeResponse)
def read_employee(employee_id: str, db: Session = Depends(get_db)):
    """
    Retrieve a specific employee by their ID.
    """
    db_employee = db.query(Employee).filter(Employee.employee_id == employee_id).first()
    if db_employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {employee_id} not found"
        )
    return db_employee

@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(employee_id: str, employee: EmployeeUpdate, db: Session = Depends(get_db)):
    """
    Update an existing employee's information.
    """
    db_employee = db.query(Employee).filter(Employee.employee_id == employee_id).first()
    if db_employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {employee_id} not found"
        )
    
    # Check if email is being updated and if it already exists
    if employee.email and employee.email != db_employee.email:
        existing_email = db.query(Employee).filter(Employee.email == employee.email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email {employee.email} already in use"
            )
    
    # Update employee attributes
    update_data = employee.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_employee, key, value)
    
    try:
        db.commit()
        db.refresh(db_employee)
        return db_employee
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error updating employee: {str(e)}"
        )

@router.delete("/{employee_id}")
def delete_employee(employee_id: str, db: Session = Depends(get_db)):
    """
    Delete an employee record.
    """
    db_employee = db.query(Employee).filter(Employee.employee_id == employee_id).first()
    if db_employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {employee_id} not found"
        )
    
    # Store the employee name for the response
    employee_name = db_employee.name
    
    # Delete the employee
    db.delete(db_employee)
    db.commit()
    # Return a confirmation message with the deleted employee details
    return {
        "message": f"Employee successfully deleted",
        "deleted_employee": {
            "id": employee_id,
            "name": employee_name
        }
    }