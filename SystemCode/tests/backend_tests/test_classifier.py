import pytest
from unittest.mock import patch

def test_get_category_subcategory_resolution(client):
    """Test the classifier endpoint for categorization and resolution."""
    with patch('app.api.endpoints.classifier.get_category_subcategory_resolutions') as mock_classifier:
        # Mock the classifier response
        mock_classifier.return_value = {
            "category": "Network",
            "subCategory": "Connectivity",
            "resolutions": [
                "Restart your router and check the connection",
                "Verify that your network cable is properly connected",
                "Contact your ISP if the issue persists"
            ]
        }
        
        # Test the endpoint
        payload = {"description": "I cannot connect to the internet"}
        response = client.post("/classifier/getCategorySubCategoryResolution", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["category"] == "Network"
        assert data["subCategory"] == "Connectivity"
        assert len(data["resolutions"]) == 3

def test_assign_and_create_ticket(client):
    """Test the ticket assignment and creation endpoint."""
    # First create an employee to be assigned
    employee_data = {
        "employee_id": "EMP008",
        "name": "Frank Thomas",
        "email": "frank@example.com",
        "department": "IT Support",
        "status": "Active"
    }
    client.post("/employees/", json=employee_data)
    
    # Mock the ticket assignment function
    with patch('app.api.endpoints.classifier.assign_agent_to_ticket') as mock_assign:
        mock_assign.return_value = {
            "text": "Issue with the login page not loading properly.",
            "label": "Technical Issue",
            "sublabel": "Login Issue",
            "Action": "Investigate and resolve login issue.",
            "user_email": "user@example.com",
            "impact": "Medium",
            "urgency": "Medium",
            "severity": "Medium",
            "user_band": "E2",
            "assigned_to": "frank@example.com",
            "priority": "Medium"
        }
        
        # Test the endpoint
        payload = {
            "text": "Issue with the login page not loading properly.",
            "label": "Technical Issue",
            "sublabel": "Login Issue",
            "Action": "Investigate and resolve login issue.",
            "user_email": "user@example.com",
            "impact": "Department",
            "urgency": "Within 3 days",
            "severity": "Medium",
            "state": "Pending"
        }
        
        response = client.post("/classifier/assign-and-create-ticket", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["state"] == "Pending"
        assert data["classified_category"] == "Technical Issue"
        assert data["classified_sub_category"] == "Login Issue"
        assert data["assigned_to_email"] == "frank@example.com"
        assert data["assigned_to_name"] == "Frank Thomas"
        assert "number" in data

@pytest.mark.parametrize("answer, longest", [("impact", 100), ("urgency", 20), ("severity", 20), ("state", 20)])
def test_too_long_answers_are_refused(client, answer, longest):
    ticket = {"text": "x", "user_email": "user@example.com", "impact": "One User", "urgency": "Today", "severity": "Low"}
    response = client.post("/classifier/assign-and-create-ticket", json={**ticket, answer: "x" * (longest + 1)})
    assert response.status_code == 422
    assert client.get("/incidents/").json() == []
