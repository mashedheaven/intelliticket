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
    def __init__(self, employee_file="1000Records_incident.xlsx", sheet_name="Employee"):
        super().__init__()
        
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

    @Rule(
        OR(
            AND(Fact(priority="High"), Fact(impact_level=W(), urgency_level=W())),
            AND(Fact(impact_level="High"), Fact(priority=W(), urgency_level=W())),
            AND(Fact(urgency_level="High"), Fact(priority=W(), impact_level=W())),
            Ticket(severity="High")
        )
    )
    def assign_to_high_band_helpdesk(self):
        try:
            assigned_employee = self.find_available_employee(["M1", "E3"])
            self.declare(Fact(assigned_to=assigned_employee["Email"]))
        except ValueError as e:
            print(f"Error assigning ticket: {e}")

    @Rule(
        AND(
            OR(
                Fact(priority="Medium"),
                Fact(impact_level="Medium"),
                Fact(urgency_level="Medium"),
                Ticket(severity="Medium")
            ),
            NOT(OR(
                Fact(priority="High"),
                Fact(impact_level="High"),
                Fact(urgency_level="High"),
                Ticket(severity="High")
            ))
        )
    )
    def assign_to_mid_band_helpdesk(self):
        try:
            assigned_employee = self.find_available_employee(["E2"])
            self.declare(Fact(assigned_to=assigned_employee["Email"]))
        except ValueError as e:
            print(f"Error assigning ticket: {e}")

    @Rule(
        AND(
            OR(
                Fact(priority="Low"),
                Fact(impact_level="Low"),
                Fact(urgency_level="Low"),
                Ticket(severity="Low")
            ),
            NOT(OR(
                Fact(priority="High"),
                Fact(impact_level="High"),
                Fact(urgency_level="High"),
                Ticket(severity="High"),
                Fact(priority="Medium"),
                Fact(impact_level="Medium"),
                Fact(urgency_level="Medium"),
                Ticket(severity="Medium")
            ))
        )
    )
    def assign_to_low_band_helpdesk(self):
        try:
            assigned_employee = self.find_available_employee(["E1"])
            self.declare(Fact(assigned_to=assigned_employee["Email"]))
        except ValueError as e:
            print(f"Error assigning ticket: {e}")

    def find_available_employee(self, bands):
        """Simulates finding an available employee from the given bands."""
        # 1. Filter employees from the Helpdesk department
        helpdesk_employees = self.employee_df[self.employee_df["Department"] == "Helpdesk"]
        print("Helpdesk employees after department filtering:")
        print(helpdesk_employees[['Employee ID', 'Name', 'Band', 'Email']])  # Debugging print

        # 2. Check if any employees match the specified bands
        available_employees = helpdesk_employees[helpdesk_employees["Band"].isin(bands)]
        print(f"Matching employees after band filtering: {', '.join(bands)}")
        print(available_employees[['Employee ID', 'Name', 'Band', 'Email']])  # Debugging print

        # 4. Return the first available employee (or other desired attributes)
        if not available_employees.empty:
            print(f"Returning the first available employee: {available_employees.iloc[0]['Name']}")
            return available_employees.iloc[0]  # Return the entire row (Series)
        else:
            raise ValueError("No available employee found in the specified bands and department.")

def assign_agent_to_ticket(ticket, employee_file="1000Records_incident.xlsx", sheet_name="Employee"):
    """
    Processes a ticket using the decision engine to determine the assigned employee and update ticket attributes.
    
    Args:
        ticket: A dictionary representing the ticket.
        employee_file: File path to employee data Excel file.
        sheet_name: Sheet name to use from the Excel file.
        
    Returns:
        A dictionary representing the updated ticket with assigned_to email and updated attributes.
    """
    engine = TicketAssignment(employee_file, sheet_name)
    engine.reset()

    user_email = ticket.get('user_email')
    if user_email:
        user_row = engine.employee_df[engine.employee_df['Email'] == user_email]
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
