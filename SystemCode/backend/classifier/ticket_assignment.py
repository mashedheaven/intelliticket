import pandas as pd
import os
from functools import lru_cache
from experta import *

CLASSIFIER_DIR = os.path.dirname(os.path.abspath(__file__))
BANDS = ["M1", "E3", "E2", "E1"]  # most senior first

def read_staff_sheet(employee_file="1000Records_incident.xlsx", sheet_name="Employee"):
    """Reads the staff spreadsheet. Only opens it again after somebody has changed it."""
    path = os.path.join(CLASSIFIER_DIR, employee_file)
    return _read_staff_sheet(path, sheet_name, os.path.getmtime(path))

@lru_cache(maxsize=4)
def _read_staff_sheet(path, sheet_name, changed):
    return pd.read_excel(path, sheet_name=sheet_name)

def combine_staff(staff, sheet):
    """
    The staff records from the database count. The spreadsheet only fills the gaps: people the
    database doesn't know, and the help desk for as long as the database doesn't have one.
    """
    if not staff:
        return sheet
    staff = pd.DataFrame(staff)
    missing = sheet[~sheet["Email"].str.lower().isin(staff["Email"].str.lower())]
    if (staff["Department"] == "Helpdesk").any():
        missing = missing[missing["Department"] != "Helpdesk"]
    return pd.concat([staff, missing], ignore_index=True)

class Ticket(Fact):
    """Represents a ticket with its attributes."""
    pass

class Employee(Fact):
    """Represents an employee with their attributes."""
    pass

class TicketAssignment(KnowledgeEngine):
    def __init__(self, employee_df, open_tickets=None):
        super().__init__()
        self.employee_df = employee_df
        self.open_tickets = open_tickets or {}  # email in lower case -> number of open tickets

    @Rule(Ticket(user_band=MATCH.user_band))
    def assign_requester_level(self, user_band):
        if user_band in ["M1", "E3"]:
            self.declare(Fact(requester_level="High"))
        elif user_band in ["E2"]:
            self.declare(Fact(requester_level="Medium"))
        else:
            self.declare(Fact(requester_level="Low"))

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
        Fact(requester_level=MATCH.requester_level),
        Fact(impact_level=MATCH.impact_level),
        Fact(urgency_level=MATCH.urgency_level),
        Fact(severity=MATCH.severity)
    )
    def assign_level(self, requester_level, impact_level, urgency_level, severity):
        """A ticket is as serious as the most serious of its four ratings.

        This must wait for all four. Deciding on fewer makes the result depend on the order
        the rules fire in, which changes every time Python starts.
        """
        ratings = [requester_level, impact_level, urgency_level, severity]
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
        # 1. Only people from the help desk who still work here
        staff = self.employee_df
        available_employees = staff[
            (staff["Department"] == "Helpdesk") & (staff["Status"].fillna("Active") == "Active") & staff["Band"].isin(bands)
        ]

        # 2. Return the one with the fewest open tickets (the first of them, if several are equal)
        if available_employees.empty:
            raise ValueError(f"No available help desk employee found in band {' or '.join(bands)}.")
        open_tickets = available_employees["Email"].str.lower().map(lambda email: self.open_tickets.get(email, 0))
        return available_employees.loc[open_tickets.idxmin()]  # The entire row (Series)

def assign_agent_to_ticket(ticket, employee_file="1000Records_incident.xlsx", sheet_name="Employee", open_tickets=None, staff=None):
    """
    Processes a ticket using the decision engine to determine the assigned employee and update ticket attributes.
    
    Args:
        ticket: A dictionary representing the ticket.
        employee_file: File path to employee data Excel file.
        sheet_name: Sheet name to use from the Excel file.
        open_tickets: How many open tickets each agent has, by lower-case email. Agents not listed have none.
        staff: The staff records from the database, as dictionaries with the column names of the Excel file.
        
    Returns:
        A dictionary representing the updated ticket with assigned_to email and updated attributes.
        Its priority is the level the ticket was routed by.
    """
    employee_df = combine_staff(staff, read_staff_sheet(employee_file, sheet_name))
    engine = TicketAssignment(employee_df, open_tickets)
    engine.reset()

    # The API lower-cases the domain, so compare without looking at capitals
    user_email = ticket.get('user_email') or ""
    user_row = employee_df[employee_df['Email'].str.lower() == user_email.lower()]
    band = None if user_row.empty else user_row.iloc[0]['Band']
    ticket['user_band'] = band if band in BANDS else None  # not known counts as the lowest band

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
        if 'level' in fact:
            priority = fact['level']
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
