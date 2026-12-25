import pytest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

def test_database_connection(db_session):
    """Test that the database connection is working."""
    try:
        # Execute a simple query
        result = db_session.execute(text("SELECT 1")).scalar()
        assert result == 1
    except SQLAlchemyError as e:
        pytest.fail(f"Database connection test failed: {e}")

def test_transaction_rollback(db_session):
    """Test that transactions are properly rolled back."""
    from app.models.employee import Employee
    
    # Add an employee
    employee = Employee(
        employee_id="TEMP001",
        name="Temporary Employee",
        email="temp@example.com",
        status="Active"
    )
    db_session.add(employee)
    db_session.flush()
    
    # Verify the employee exists within the transaction
    result = db_session.query(Employee).filter_by(employee_id="TEMP001").first()
    assert result is not None
    assert result.name == "Temporary Employee"
    
    # Without a commit, nothing is kept
    db_session.rollback()
    assert db_session.query(Employee).filter_by(employee_id="TEMP001").first() is None

def test_database_constraints(client):
    """Test that database constraints are enforced."""
    # Create an employee
    employee_data = {
        "employee_id": "EMP011",
        "name": "Unique Employee",
        "email": "unique@example.com",
        "status": "Active"
    }
    client.post("/employees/", json=employee_data)
    
    # Try to create another employee with the same email (should fail)
    duplicate_data = {
        "employee_id": "EMP012",
        "name": "Duplicate Employee",
        "email": "unique@example.com",  # Same email
        "status": "Active"
    }
    response = client.post("/employees/", json=duplicate_data)
    assert response.status_code == 400  # Bad request due to constraint violation
    
    # Try to create another employee with the same ID (should fail)
    duplicate_id_data = {
        "employee_id": "EMP011",  # Same ID
        "name": "Another Employee",
        "email": "another@example.com",
        "status": "Active"
    }
    response = client.post("/employees/", json=duplicate_id_data)
    assert response.status_code == 400  # Bad request due to constraint violation
