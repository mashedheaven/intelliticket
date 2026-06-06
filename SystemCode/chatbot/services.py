import requests

API_URL = "http://127.0.0.1:8000"

def get_employee_name_by_email(email):
    try:
        response = requests.get(f"{API_URL}/employees")
        if response.status_code == 200:
            employees = response.json()
            for employee in employees:
                if employee.get("email").lower() == email.lower():
                    return employee.get("name")
            return None
        return None
    except Exception:
        return None

def check_ticket_status(ticket_id):
    try:
        response = requests.get(f"{API_URL}/incidents/{ticket_id}")
        if response.status_code == 200:
            return True, response.json()
        return False, None
    except Exception as e:
        return False, str(e)

def get_issue_resolution(description):
    try:
        response = requests.post(f"{API_URL}/classifier/getCategorySubCategoryResolution", json={"description": description})
        if response.status_code == 200:
            return True, response.json()
        return False, None
    except Exception as e:
        return False, str(e)

def create_resolved_ticket():
    try:
        payload = {
            "state": "Resolved",
            "short_description": "Invalid Incident"
        }
        response = requests.post(f"{API_URL}/incidents", json=payload)
        if response.status_code == 200:
            return True, response.json().get("number")
        return False, None
    except Exception as e:
        return False, str(e)

def assign_and_create_ticket(payload):
    try:
        response = requests.post(f"{API_URL}/classifier/assign-and-create-ticket", json=payload)
        if response.status_code == 200:
            return True, response.json()
        return False, None
    except Exception as e:
        return False, str(e)
