import pandas as pd
import os
from experta import *

class Ticket(Fact):
    """Represents a ticket with its attributes."""
    pass

class Employee(Fact):
    """Represents an employee with their attributes."""
    pass

class TicketAssignment(KnowledgeEngine):
    def __init__(self, employee_file="1000Records_incident.xlsx", sheet_name="Employee", open_tickets=None):
        super().__init__()
        self.open_tickets = open_tickets or {}  # email in lower case -> number of open tickets
        
        # Get the absolute path of the classifier folder and create the full file path
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # Current script's directory
        CLASSIFIER_DIR = os.path.join(BASE_DIR, '..', 'classifier')  # Go up one level, then into 'classifier'
        employee_file_path = os.path.join(CLASSIFIER_DIR, employee_file)  # Full path to the file
        
        # Load employee data directly from the Excel file
        self.employee_df = pd.read_excel(employee_file_path, sheet_name=sheet_name)
        print(f"Employee file loaded from: {employee_file_path}")  # Debugging print

    @Rule(Ticket(user_band=MATCH.user_band))
    def assign_priority(self, user_band):
        if user_band in ["M1", "E3"]:
            self.declare(Fact(priority="High"))
        elif user_band in ["E2"]:
            self.declare(Fact(priority="Medium"))
        else:
            self.declare(Fact(priority="Low"))

    @Rule(Ticket(impact=MATCH.impact))
    def assign_impact_level(self, impact):
        if impact in ["Global", "Several Users"]:
            self.declare(Fact(impact_level="High"))
        elif impact == "Department":
            self.declare(Fact(impact_level="Medium"))
        else:
            self.declare(Fact(impact_level="Low"))

    @Rule(Ticket(urgency=MATCH.urgency))
    def assign_urgency_level(self, urgency):
        if urgency in ["Immediate", "Today"]:
            self.declare(Fact(urgency_level="High"))
        elif urgency == "Within 3 days":
            self.declare(Fact(urgency_level="Medium"))
        else:
            self.declare(Fact(urgency_level="Low"))

    @Rule(Ticket(severity=MATCH.severity))
    def assign_severity(self, severity):
        if severity in ["Low", "Medium", "High"]:
            self.declare(Fact(severity=severity))
        else:
            self.declare(Fact(severity="Low"))

    @Rule(
        Fact(priority=MATCH.priority),
        Fact(impact_level=MATCH.impact_level),
        Fact(urgency_level=MATCH.urgency_level),
        Fact(severity=MATCH.severity)
    )
    def assign_level(self, priority, impact_level, urgency_level, severity):
        """A ticket is as serious as the most serious of its four ratings.

        This must wait for all four. Deciding on fewer makes the result depend on the order
        the rules fire in, which changes every time Python starts.
        """
        ratings = [priority, impact_level, urgency_level, severity]
        if "High" in ratings:
            self.declare(Fact(level="High"))
        elif "Medium" in ratings:
            self.declare(Fact(level="Medium"))
        else:
            self.declare(Fact(level="Low"))

    @Rule(Fact(level="High"))
    def assign_to_high_band_helpdesk(self):
        try:
            assigned_employee = self.find_available_employee(["M1", "E3"])
            self.declare(Fact(assigned_to=assigned_employee["Email"]))
        except ValueError as e:
            print(f"Error assigning ticket: {e}")

    @Rule(Fact(level="Medium"))
    def assign_to_mid_band_helpdesk(self):
        try:
            assigned_employee = self.find_available_employee(["E2"])
            self.declare(Fact(assigned_to=assigned_employee["Email"]))
        except ValueError as e:
            print(f"Error assigning ticket: {e}")

    @Rule(Fact(level="Low"))
    def assign_to_low_band_helpdesk(self):
        try:
            assigned_employee = self.find_available_employee(["E1"])
            self.declare(Fact(assigned_to=assigned_employee["Email"]))
        except ValueError as e:
            print(f"Error assigning ticket: {e}")

    def find_available_employee(self, bands):
        """Finds the help desk employee in the given bands with the fewest open tickets."""
        # 1. Filter employees from the Helpdesk department
        helpdesk_employees = self.employee_df[self.employee_df["Department"] == "Helpdesk"]
        print("Helpdesk employees after department filtering:")
        print(helpdesk_employees[['Employee ID', 'Name', 'Band', 'Email']])  # Debugging print

        # 2. Check if any employees match the specified bands
        available_employees = helpdesk_employees[helpdesk_employees["Band"].isin(bands)]
        print(f"Matching employees after band filtering: {', '.join(bands)}")
        print(available_employees[['Employee ID', 'Name', 'Band', 'Email']])  # Debugging print

        # 3. Return the one with the fewest open tickets (the first of them, if several are equal)
        if not available_employees.empty:
            open_tickets = available_employees["Email"].str.lower().map(lambda email: self.open_tickets.get(email, 0))
            employee = available_employees.loc[open_tickets.idxmin()]
            print(f"Returning the employee with the fewest open tickets: {employee['Name']}")
            return employee  # Return the entire row (Series)
        else:
            raise ValueError("No available employee found in the specified bands and department.")

def assign_agent_to_ticket(ticket, employee_file="1000Records_incident.xlsx", sheet_name="Employee", open_tickets=None):
    """
    Processes a ticket using the decision engine to determine the assigned employee and update ticket attributes.
    
    Args:
        ticket: A dictionary representing the ticket.
        employee_file: File path to employee data Excel file.
        sheet_name: Sheet name to use from the Excel file.
        open_tickets: How many open tickets each agent has, by lower-case email. Agents not listed have none.
        
    Returns:
        A dictionary representing the updated ticket with assigned_to email and updated attributes.
    """
    engine = TicketAssignment(employee_file, sheet_name, open_tickets)
    engine.reset()

    user_email = ticket.get('user_email')
    if user_email:
        # The API lower-cases the domain, so compare without looking at capitals
        user_row = engine.employee_df[engine.employee_df['Email'].str.lower() == user_email.lower()]
        if not user_row.empty:
            ticket['user_band'] = user_row.iloc[0]['Band']
        else:
            print(f"Warning: User email {user_email} not found in employee data.")
            ticket['user_band'] = None  # or set a default if needed

    # Declare ticket facts
    engine.declare(Ticket(**ticket))
    engine.run()

    assigned_email = None
    priority = None
    urgency_level = None
    impact_level = None
    severity = None

    # Loop through engine facts to retrieve the necessary information
    for fact in engine.facts.values():
        if 'assigned_to' in fact:
            assigned_email = fact['assigned_to']
        if 'priority' in fact:
            priority = fact['priority']
        if 'impact_level' in fact:
            impact_level = fact['impact_level']
        if 'urgency_level' in fact:
            urgency_level = fact['urgency_level']
        if 'severity' in fact:
            severity = fact['severity']

    # Update ticket if assigned
    if assigned_email:
        ticket["assigned_to"] = assigned_email
        ticket["priority"] = priority
        ticket["urgency"] = urgency_level
        ticket["impact"] = impact_level
        ticket["severity"] = severity
        return ticket
    else:
        ticket["assigned_to"] = "support@itms.com"
        ticket["priority"] = priority
        ticket["urgency"] = urgency_level
        ticket["impact"] = impact_level
        ticket["severity"] = severity
        return ticket
