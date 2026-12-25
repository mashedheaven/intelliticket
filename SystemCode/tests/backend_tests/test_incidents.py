from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest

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

####################### NUMBERS #######################

def test_tickets_created_at_the_same_moment(client):
    """They used to read the same highest number, and all but one of them failed."""
    with ThreadPoolExecutor(8) as senders:
        responses = list(senders.map(lambda i: client.post("/incidents/", json={"short_description": str(i)}), range(24)))
    assert [response.status_code for response in responses] == [200] * 24
    assert sorted(response.json()["number"] for response in responses) == [f"INC{i:07}" for i in range(1, 25)]

def test_tickets_can_bring_their_own_number_and_dates(client):
    """This is how the import notebook adds tickets from the spreadsheet."""
    ticket = {
        "number": "INC2200517", "state": "Closed", "short_description": "Imported",
        "created_at": "2024-03-01T08:00:00", "updated_at": "2024-03-04T09:30:00", "resolution_date_time": "2024-03-02T10:00:00"
    }
    assert client.post("/incidents/", json=ticket).status_code == 200
    saved = client.get("/incidents/INC2200517").json()
    assert {field: saved[field] for field in ticket} == ticket

    # The same number can't be used twice, and new tickets carry on after it
    response = client.post("/incidents/", json=ticket)
    assert response.status_code == 400
    assert response.json()["detail"] == "Incident INC2200517 already exists"
    assert client.post("/incidents/", json={"state": "New"}).json()["number"] == "INC2200518"

@pytest.mark.parametrize("number", ["INC-TEST", "INC12A", "REQ0000009"])
def test_unusual_numbers_do_not_block_new_tickets(client, number):
    client.post("/incidents/", json={"number": number})
    response = client.post("/incidents/", json={"state": "New"})
    assert response.status_code == 200
    assert response.json()["number"] == "INC0000001"

####################### STATES AND DATES #######################

def test_resolve_with_a_json_body(client):
    number = client.post("/incidents/", json={"state": "New"}).json()["number"]
    details = {"resolution_notes": "Replaced the cable", "resolution_codes": "Fixed"}
    data = client.put(f"/incidents/{number}/resolve", json=details).json()
    assert data["state"] == "Resolved"
    assert {field: data[field] for field in details} == details

def test_closing_keeps_the_date_and_reopening_clears_it(client):
    solved = "2024-03-02T10:00:00"
    number = client.post("/incidents/", json={"state": "Resolved", "resolution_date_time": solved}).json()["number"]
    assert client.put(f"/incidents/{number}", json={"state": "Closed"}).json()["resolution_date_time"] == solved

    reopened = client.put(f"/incidents/{number}", json={"state": "In Progress"}).json()
    assert reopened["resolution_date_time"] is None
    assert datetime.now() - datetime.fromisoformat(reopened["reopen_date"]) < timedelta(minutes=1)

def test_a_date_alone_does_not_make_a_ticket_resolved(client):
    """Many supplied tickets that are still open have a resolution date."""
    for state in ("Resolved", "Closed", "Pending", "Cancelled"):
        client.post("/incidents/", json={"state": state, "resolution_date_time": datetime.now().isoformat()})
    for path in ("/incidents/resolved", "/incidents/resolved/"):
        assert [ticket["state"] for ticket in client.get(path).json()] == ["Resolved", "Closed"]
    analytics = client.get("/incidents/analytics/resolution-time").json()
    assert (analytics["resolved_incidents_count"], analytics["unresolved_incidents_count"]) == (2, 1)

def test_average_resolution_time(client):
    now = datetime.now()
    # The last one was "solved" before it was created, like tickets that got the day of the import as their creation date
    for created, solved in ((now - timedelta(hours=10), now), (now - timedelta(hours=30), now), (now, now - timedelta(days=9))):
        client.post("/incidents/", json={"state": "Closed", "created_at": created.isoformat(), "resolution_date_time": solved.isoformat()})
    average = client.get("/incidents/analytics/resolution-time").json()["average_resolution_time_hours"]
    assert average == pytest.approx(20)

####################### THE REST #######################

def test_pages_stay_in_order_after_a_change(client):
    numbers = [client.post("/incidents/", json={"state": "New"}).json()["number"] for _ in range(6)]
    client.put(f"/incidents/{numbers[0]}", json={"state": "In Progress"})
    pages = [client.get(f"/incidents/?skip={skip}&limit=2").json() for skip in (0, 2, 4)]
    assert [ticket["number"] for page in pages for ticket in page] == numbers

def test_delete_incident_with_comments(client):
    number = client.post("/incidents/", json={"state": "New"}).json()["number"]
    client.post("/comments/", json={"ticket_id": number, "author": "Rita", "comment": "Any news?", "type": "Additional comment"})
    assert client.delete(f"/incidents/{number}").status_code == 200
    assert client.get("/comments/").json() == []

def test_too_long_values_are_refused(client):
    response = client.post("/incidents/", json={"severity": "User productivity impacted"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "severity"]
