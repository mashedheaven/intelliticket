from urllib.parse import quote
import requests

API_URL = "http://127.0.0.1:8000"
TIMEOUT = 30  # seconds; classification runs a BERT model on the CPU

def _call(method, path, **kwargs):
    """(True, json) on success, (False, status code) if the API said no, (False, None) if it couldn't be reached."""
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=TIMEOUT, **kwargs)
        if response.status_code == 200:
            return True, response.json()
        return False, response.status_code
    except (requests.RequestException, ValueError):
        return False, None

def get_employee_name_by_email(email):
    success, employees = _call("GET", "/employees/", params={"email": email})
    if success:
        for employee in employees:
            if (employee.get("email") or "").lower() == email.lower():
                return employee.get("name")
    return None

def check_ticket_status(ticket_id):
    # The ID is free text, so keep things like "?" or ".." from reaching a different endpoint.
    if not ticket_id.strip("."):
        return False, 404
    success, data = _call("GET", f"/incidents/{quote(ticket_id, safe='')}")
    if success and not (isinstance(data, dict) and data.get("number")):
        return False, 404
    return success, data

def get_issue_resolution(description):
    return _call("POST", "/classifier/getCategorySubCategoryResolution", json={"description": description})

def create_resolved_ticket(issue, category, subcategory, resolution):
    success, data = _call("POST", "/incidents/", json={
        "state": "Resolved",
        "short_description": issue[:100],
        "description": issue,
        "classified_category": category,
        "classified_sub_category": subcategory,
        "resolution_notes": resolution,
    })
    return success, data.get("number") if success else data

def assign_and_create_ticket(payload):
    return _call("POST", "/classifier/assign-and-create-ticket", json=payload)

def save_feedback(ticket_id, author, feedback):
    """Kept as a comment on the ticket, so the support team can read it there."""
    success, _ = _call("POST", "/comments/", json={
        "ticket_id": ticket_id,
        "author": author,
        "type": "Additional comment",
        "comment": f"Chatbot feedback: {feedback}",
    })
    return success
