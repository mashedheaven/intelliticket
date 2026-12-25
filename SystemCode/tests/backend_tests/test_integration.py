from unittest.mock import patch

def test_end_to_end_ticket_workflow(client):
    """Test the entire ticket workflow from creation to resolution."""
    # 1. Create an employee
    employee_data = {
        "employee_id": "EMP009",
        "name": "Grace Lee",
        "email": "grace@example.com",
        "department": "IT Support",
        "status": "Active"
    }
    client.post("/employees/", json=employee_data)
    
    # 2. Create a new incident
    incident_data = {
        "priority": "High",
        "state": "New",
        "short_description": "Integration test",
        "description": "Testing the full ticket workflow",
        "requester_email": "user@example.com",
        "assigned_to_employee_id": "EMP009"
    }
    response = client.post("/incidents/", json=incident_data)
    assert response.status_code == 200
    incident_number = response.json()["number"]
    
    # 3. Update the incident
    update_data = {
        "state": "In Progress",
        "priority": "Medium"
    }
    response = client.put(f"/incidents/{incident_number}", json=update_data)
    assert response.status_code == 200
    assert response.json()["state"] == "In Progress"
    
    # 4. Resolve the incident
    resolution_notes = "Issue resolved by following standard procedure"
    response = client.put(
        f"/incidents/{incident_number}/resolve?resolution_notes={resolution_notes}"
    )
    assert response.status_code == 200
    resolved_incident = response.json()
    assert resolved_incident["state"] == "Resolved"
    assert resolved_incident["resolution_notes"] == resolution_notes
    assert resolved_incident["resolution_date_time"] is not None
    
    # 5. Verify the incident appears in resolved incidents
    response = client.get("/incidents/resolved/")
    assert response.status_code == 200
    resolved_incidents = response.json()
    assert any(inc["number"] == incident_number for inc in resolved_incidents)

def test_classifier_to_ticket_integration(client):
    """Test the integration between classifier and ticket creation."""
    # This test requires mocking the classifier
    with patch('app.api.endpoints.classifier.get_category_subcategory_resolutions') as mock_classifier:
        # Mock the classifier response
        mock_classifier.return_value = {
            "category": "Hardware",
            "subCategory": "Printer",
            "resolutions": [
                "Check printer connection",
                "Verify printer has paper and ink",
                "Restart the printer"
            ]
        }
        
        # 1. Create an employee
        employee_data = {
            "employee_id": "EMP010",
            "name": "Henry Wilson",
            "email": "henry@example.com",
            "department": "IT Support",
            "status": "Active"
        }
        client.post("/employees/", json=employee_data)
        
        # 2. Get classification for an issue
        classification_payload = {"description": "My printer is not working"}
        response = client.post("/classifier/getCategorySubCategoryResolution", json=classification_payload)
        assert response.status_code == 200
        classification = response.json()
        
        # 3. Create a ticket using the classification
        with patch('app.api.endpoints.classifier.assign_agent_to_ticket') as mock_assign:
            mock_assign.return_value = {
                "text": "My printer is not working",
                "label": classification["category"],
                "sublabel": classification["subCategory"],
                "Action": classification["resolutions"][0],
                "user_email": "user@example.com",
                "impact": "Medium",
                "urgency": "Medium",
                "severity": "Medium",
                "assigned_to": "henry@example.com",
                "priority": "Medium"
            }
            
            ticket_payload = {
                "text": "My printer is not working",
                "label": classification["category"],
                "sublabel": classification["subCategory"],
                "Action": classification["resolutions"][0],
                "user_email": "user@example.com",
                "impact": "Department",
                "urgency": "Today",
                "severity": "Medium"
            }
            
            response = client.post("/classifier/assign-and-create-ticket", json=ticket_payload)
            assert response.status_code == 200
            ticket = response.json()
            
            # 4. Verify the ticket was created with correct classification
            assert ticket["classified_category"] == classification["category"]
            assert ticket["classified_sub_category"] == classification["subCategory"]
            assert ticket["assigned_to_email"] == "henry@example.com"
            assert ticket["assigned_to_name"] == "Henry Wilson"
