
import pytest

def test_create_issue_resolution(client):
    """Test creating a new issue resolution."""
    resolution_data = {
        "issue_category": "Network",
        "issue_sub_category": "Connectivity",
        "possible_fix": "Restart your router and check the connection"
    }
    
    response = client.post("/issue-resolutions/", json=resolution_data)
    assert response.status_code == 201
    data = response.json()
    assert data["issue_category"] == "Network"
    assert data["issue_sub_category"] == "Connectivity"
    assert data["possible_fix"] == "Restart your router and check the connection"

def test_get_issue_resolutions_with_filters(client):
    """Test retrieving issue resolutions with filters."""
    # Create multiple resolutions
    resolutions = [
        {
            "issue_category": "Software",
            "issue_sub_category": "Installation",
            "possible_fix": "Run the installer as administrator"
        },
        {
            "issue_category": "Software",
            "issue_sub_category": "Updates",
            "possible_fix": "Check for updates in the software settings"
        },
        {
            "issue_category": "Hardware",
            "issue_sub_category": "Printer",
            "possible_fix": "Ensure the printer is connected and has paper"
        }
    ]
    
    for res in resolutions:
        client.post("/issue-resolutions/", json=res)
    
    # Test category filter
    response = client.get("/issue-resolutions/?category=Software")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2
    assert all(res["issue_category"] == "Software" for res in data)
    
    # Test subcategory filter
    response = client.get("/issue-resolutions/?subcategory=Printer")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert all(res["issue_sub_category"] == "Printer" for res in data)

def test_update_issue_resolution(client):
    """Test updating an issue resolution."""
    # First create a resolution
    resolution_data = {
        "issue_category": "Account",
        "issue_sub_category": "Password",
        "possible_fix": "Reset your password through the forgot password link"
    }
    response = client.post("/issue-resolutions/", json=resolution_data)
    resolution_id = response.json()["id"]
    
    # Then update the resolution
    update_data = {
        "issue_category": "Account",
        "issue_sub_category": "Password",
        "possible_fix": "Use the forgot password feature or contact IT support"
    }
    response = client.put(f"/issue-resolutions/{resolution_id}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["possible_fix"] == "Use the forgot password feature or contact IT support"

def test_delete_issue_resolution(client):
    """Test deleting an issue resolution."""
    # First create a resolution
    resolution_data = {
        "issue_category": "Email",
        "issue_sub_category": "Delivery",
        "possible_fix": "Check your spam folder or contact the sender"
    }
    response = client.post("/issue-resolutions/", json=resolution_data)
    resolution_id = response.json()["id"]
    
    # Then delete the resolution
    response = client.delete(f"/issue-resolutions/{resolution_id}")
    assert response.status_code == 204
    
    # Verify deletion
    response = client.get(f"/issue-resolutions/{resolution_id}")
    assert response.status_code == 404
