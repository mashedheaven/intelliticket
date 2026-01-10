
import pytest
from unittest.mock import patch, MagicMock

def test_get_category_subcategory_resolution(client):
    """Test the classifier endpoint for categorization and resolution."""
    # This test may need mocking depending on your implementation
    with patch('classifier.prediction_utils.get_category_subcategory_resolutions') as mock_classifier:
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
        response = client.post("/api/classifier/getCategorySubCategoryResolution", json=payload)
        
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
    with patch('classifier.ticket_assignment.assign_agent_to_ticket') as mock_assign:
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
        
        response = client.post("/api/classifier/assign-and-create-ticket", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["state"] == "Pending"
        assert data["classified_category"] == "Technical Issue"
        assert data["classified_sub_category"] == "Login Issue"
        assert data["assigned_to_email"] == "frank@example.com"
        assert data["assigned_to_name"] == "Frank Thomas"
        assert "number" in data
