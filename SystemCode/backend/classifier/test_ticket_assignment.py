import pandas as pd
from ticket_assignment import assign_agent_to_ticket

# Create a sample ticket (this could come from an actual application, FastAPI, etc.)
# ticket = {
#     "text": "Issue with the login page not loading properly.",
#     "label": "Technical Issue",
#     "sublabel": "Login Issue",
#     "action": "Investigate and resolve login issue.",
#     "user_email": "kelly.carrillo@Company1.com",  # Employee band (could be M1, E2, E3, etc.)
#     "impact": "Site Impact/Department",
#     "urgency": "Within 3 days",
#     "severity": "Medium"
# }

# ticket = {
#  "text": "Issue with the login page not loading properly.",
#  "label": "Technical Issue",
#  "sublabel": "Login Issue",
#   "action": "Investigate and resolve login issue.",
#   "user_email": "amy.young@Company1.com",
#   "impact": "Site Impact/Department",
#   "urgency": "Within 3 days",
#   "severity": "Medium",
# }

ticket = {
    "text": "Host is down",
    "label": "",
    "sublabel": "",
    "action": "",
    "user_email": "lisa.chaney@Company1.com",
    "impact": "One User",
    "urgency": "Immediate",
    "severity": "Low",
}

# ticket = {
#     "text": "Host is down",
#     "label": "",
#     "sublabel": "",
#     "action": "",
#     "user_email": "lisa.chaney@Company1.com",
#     "impact": "Department",
#     "urgency": "Today",
#     "severity": "Low"
# }


# Process the ticket using the function from ticket_assignment.py
updated_ticket = assign_agent_to_ticket(ticket)

# Print the result
if updated_ticket:
    print("Ticket processed successfully!")
    print(updated_ticket)
else:
    print("Failed to process ticket.")
