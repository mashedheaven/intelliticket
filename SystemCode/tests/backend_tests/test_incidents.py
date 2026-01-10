
import pytest
from datetime import datetime, timedelta

def test_create_incident_auto_number(client):
    """Test creating an incident with auto-generated number."""
    incident_data = {
        "priority": "High",
        "state": "New",
        "short_description": "Test incident",
        "description": "This is a test incident",
        "requester_email": "test@example.com"
    }
    
    response = client.post("/incidents/", json=incident_data)
    assert response.status_code == 200
    data = response.json()
    assert "number" in data
    assert data["number"].startswith("INC")
    assert data["priority"] == "High"

def test_create_incident_with_employee_reference(client):
    """Test creating an incident with employee references."""
    # First create an employee
    employee_data = {
        "employee_id": "EMP007",
        "name": "Eve Jackson",
        "email": "eve@example.com",
        "status": "Active"
    }
    client.post("/employees/", json=employee_data)
    
    # Create incident with employee reference
    incident_data = {
        "priority": "Medium",
        "state": "New",
        "short_description": "Employee reference test",
        "description": "Testing employee references",
        "requester_employee_id": "EMP007"
    }
    
    response = client.post("/incidents/", json=incident_data)
    assert response.status_code == 200
    data = response.json()
    assert data["requester_employee_id"] == "EMP007"
    assert data["requester_name"] == "Eve Jackson"
    assert data["requester_email"] == "eve@example.com"

def test_get_incidents_with_filters(client):
    """Test retrieving incidents with filters."""
    # Create multiple incidents
    incidents = [
        {
            "priority": "High",
            "state": "New",
            "short_description": "Critical issue",
            "description": "This is a critical issue"
        },
        {
            "priority": "Low",
            "state": "In Progress",
            "short_description": "Minor issue",
            "description": "This is a minor issue"
        }
    ]
    
    for inc in incidents:
        client.post("/incidents/", json=inc)
    
    # Test priority filter
    response = client.get("/incidents/?priority=High")
    assert response.status_code == 200
    data = response.json()
    assert any(inc["priority"] == "High" for inc in data)
    
    # Test state filter
    response = client.get("/incidents/?state=In+Progress")
    assert response.status_code == 200
    data = response.json()
    assert any(inc["state"] == "In Progress" for inc in data)

def test_update_incident(client):
    """Test updating an incident."""
    # First create an incident
    incident_data = {
        "priority": "Medium",
        "state": "New",
        "short_description": "Update test",
        "description": "Testing incident updates"
    }
    response = client.post("/incidents/", json=incident_data)
    incident_number = response.json()["number"]
    
    # Then update the incident
    update_data = {
        "priority": "High",
        "state": "In Progress",
        "short_description": "Updated test"
    }
    response = client.put(f"/incidents/{incident_number}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["priority"] == "High"
    assert data["state"] == "In Progress"
    assert data["short_description"] == "Updated test"

def test_resolve_incident(client):
    """Test resolving an incident."""
    # First create an incident
    incident_data = {
        "priority": "Medium",
        "state": "New",
        "short_description": "Resolution test",
        "description": "Testing incident resolution"
    }
    response = client.post("/incidents/", json=incident_data)
    incident_number = response.json()["number"]
    
    # Then resolve the incident
    resolution_notes = "Issue resolved by restarting the service"
    response = client.put(
        f"/incidents/{incident_number}/resolve?resolution_notes={resolution_notes}"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["state"] == "Resolved"
    assert data["resolution_notes"] == resolution_notes
    assert data["resolution_date_time"] is not None

def test_get_resolved_incidents(client):
    """Test retrieving only resolved incidents."""
    # Create a resolved incident
    incident_data = {
        "priority": "High",
        "state": "Resolved",
        "short_description": "Already resolved",
        "description": "This incident is already resolved",
        "resolution_date_time": datetime.now().isoformat()
    }
    client.post("/incidents/", json=incident_data)
    
    # Test resolved incidents endpoint
    response = client.get("/incidents/resolved/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert all(inc["resolution_date_time"] is not None for inc in data)

def test_resolution_time_analytics(client):
    """Test incident resolution time analytics."""
    # Create some resolved incidents
    for i in range(3):
        incident_data = {
            "priority": "Medium",
            "state": "Resolved",
            "short_description": f"Analytics test {i}",
            "description": "Testing analytics",
            "created_at": (datetime.now() - timedelta(days=5)).isoformat(),
            "resolution_date_time": datetime.now().isoformat()
        }
        client.post("/incidents/", json=incident_data)
    
    # Test analytics endpoint
    response = client.get("/incidents/analytics/resolution-time")
    assert response.status_code == 200
    data = response.json()
    assert "average_resolution_time_hours" in data
    assert "resolved_incidents_count" in data
    assert "unresolved_incidents_count" in data
    assert data["resolved_incidents_count"] >= 3

def test_delete_incident(client):
    """Test deleting an incident."""
    # First create an incident
    incident_data = {
        "priority": "Low",
        "state": "New",
        "short_description": "Deletion test",
        "description": "Testing incident deletion"
    }
    response = client.post("/incidents/", json=incident_data)
    incident_number = response.json()["number"]
    
    # Then delete the incident
    response = client.delete(f"/incidents/{incident_number}")
    assert response.status_code == 200
    
    # Verify deletion
    response = client.get(f"/incidents/{incident_number}")
    assert response.status_code == 404
