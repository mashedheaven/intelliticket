from datetime import date

def test_create_employee(client):
    """Test creating a new employee."""
    employee_data = {
        "employee_id": "EMP001",
        "name": "John Doe",
        "email": "john.doe@example.com",
        "phone": "1234567890",
        "band": "E3",
        "department": "IT",
        "designation": "Software Engineer",
        "manager_email": "manager@example.com",
        "date_joined": str(date.today()),
        "status": "Active"
    }
    
    response = client.post("/employees/", json=employee_data)
    assert response.status_code == 201
    data = response.json()
    assert data["employee_id"] == "EMP001"
    assert data["email"] == "john.doe@example.com"

def test_get_employee(client):
    """Test retrieving an employee by ID."""
    # First create an employee
    employee_data = {
        "employee_id": "EMP002",
        "name": "Jane Smith",
        "email": "jane.smith@example.com",
        "phone": "9876543210",
        "band": "M1",
        "department": "HR",
        "designation": "HR Manager",
        "status": "Active"
    }
    client.post("/employees/", json=employee_data)
    
    # Then retrieve the employee
    response = client.get("/employees/EMP002")
    assert response.status_code == 200
    data = response.json()
    assert data["employee_id"] == "EMP002"
    assert data["name"] == "Jane Smith"

def test_get_employees_with_filters(client):
    """Test retrieving employees with filters."""
    # Create multiple employees
    employees = [
        {
            "employee_id": "EMP003",
            "name": "Alice Johnson",
            "email": "alice@example.com",
            "department": "IT",
            "band": "E2",
            "status": "Active"
        },
        {
            "employee_id": "EMP004",
            "name": "Bob Williams",
            "email": "bob@example.com",
            "department": "Finance",
            "band": "E3",
            "status": "Active"
        }
    ]
    
    for emp in employees:
        client.post("/employees/", json=emp)
    
    # Test department filter
    response = client.get("/employees/?department=IT")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(emp["department"] == "IT" for emp in data)
    
    # Test band filter
    response = client.get("/employees/?band=E3")
    assert response.status_code == 200
    data = response.json()
    assert any(emp["band"] == "E3" for emp in data)

def test_update_employee(client):
    """Test updating an employee."""
    # First create an employee
    employee_data = {
        "employee_id": "EMP005",
        "name": "Charlie Brown",
        "email": "charlie@example.com",
        "department": "Sales",
        "status": "Active"
    }
    client.post("/employees/", json=employee_data)
    
    # Then update the employee
    update_data = {
        "department": "Marketing",
        "designation": "Marketing Specialist"
    }
    response = client.put("/employees/EMP005", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["department"] == "Marketing"
    assert data["designation"] == "Marketing Specialist"

def test_delete_employee(client):
    """Test deleting an employee."""
    # First create an employee
    employee_data = {
        "employee_id": "EMP006",
        "name": "Dave Miller",
        "email": "dave@example.com",
        "status": "Active"
    }
    client.post("/employees/", json=employee_data)
    
    # Then delete the employee
    response = client.delete("/employees/EMP006")
    assert response.status_code == 200
    assert response.json()["deleted_employee"] == {"id": "EMP006", "name": "Dave Miller"}
    
    # Verify deletion
    response = client.get("/employees/EMP006")
    assert response.status_code == 404

def test_employee_without_dates(client, db_session):
    """One of the supplied records has no date of its last change. That must not break the list."""
    from sqlalchemy import text

    client.post("/employees/", json={"employee_id": "EMP013", "name": "Ivy Chen", "email": "ivy@example.com"})
    db_session.execute(text("UPDATE employee SET created_at = NULL, updated_at = NULL"))
    db_session.commit()
    assert [employee["name"] for employee in client.get("/employees/").json()] == ["Ivy Chen"]
