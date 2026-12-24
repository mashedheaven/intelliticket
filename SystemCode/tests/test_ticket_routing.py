"""Checks who gets which ticket. Needs the backend's packages, but no database, model or running server.

Run from SystemCode:  python -m pytest tests/test_ticket_routing.py
"""

import itertools
import json
import os
import subprocess
import sys
from types import ModuleType

import pandas as pd
import pytest

pytest.importorskip("experta", reason="install the backend requirements to run the routing tests")

BACKEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
sys.path.insert(0, BACKEND_DIR)

from classifier import ticket_assignment  # noqa: E402

STAFF = pd.read_excel(os.path.join(BACKEND_DIR, "classifier", "1000Records_incident.xlsx"), sheet_name="Employee")
HELP_DESK = STAFF[STAFF["Department"] == "Helpdesk"].set_index("Email")["Band"].to_dict()
SENIOR = [email for email, band in HELP_DESK.items() if band in ("M1", "E3")]

# What each answer counts as. Written out again here on purpose, so a change to the rules has to be made twice.
URGENCY = {"Immediate": "High", "Today": "High", "Within 3 days": "Medium"}
IMPACT = {"Global": "High", "Several Users": "High", "Department": "Medium", "One User": "Low"}
SEVERITY = {"High": "High", "Medium": "Medium", "Low": "Low"}
REQUESTER = {"M1": "High", "E3": "High", "E2": "Medium", "E1": "Low", None: "Low"}
BANDS = {"High": {"M1", "E3"}, "Medium": {"E2"}, "Low": {"E1"}}

@pytest.fixture(autouse=True)
def staff_sheet(monkeypatch):
    """The rules open the workbook for every ticket. Read it once instead."""
    monkeypatch.setattr(ticket_assignment.pd, "read_excel", lambda *args, **kwargs: STAFF)

def requester(band):
    if band is None:
        return "nobody@example.com"
    return STAFF[(STAFF["Band"] == band) & (STAFF["Department"] != "Helpdesk")]["Email"].iloc[0]

def route(urgency="Within 3 days", impact="One User", severity="Low", email="nobody@example.com", **kwargs):
    ticket = {"text": "x", "label": "a", "sublabel": "b", "user_email": email, "urgency": urgency, "impact": impact, "severity": severity}
    return ticket_assignment.assign_agent_to_ticket(ticket, **kwargs)

####################### THE RULES #######################

@pytest.mark.parametrize("band", REQUESTER)
def test_the_most_serious_answer_picks_the_level(band):
    for urgency, impact, severity in itertools.product(URGENCY, IMPACT, SEVERITY):
        ratings = {URGENCY[urgency], IMPACT[impact], SEVERITY[severity], REQUESTER[band]}
        level = next(l for l in ("High", "Medium", "Low") if l in ratings)
        agent = route(urgency, impact, severity, requester(band))["assigned_to"]
        assert HELP_DESK.get(agent) in BANDS[level], (urgency, impact, severity, band, agent)

def test_restarting_the_backend_changes_nothing():
    """Python shuffles its hashes on every start, which used to change the order the rules fired in."""
    script = (
        "import itertools, json, sys, pandas as pd\n"
        "sheet = pd.read_excel('classifier/1000Records_incident.xlsx', sheet_name='Employee')\n"
        "pd.read_excel = lambda *a, **k: sheet\n"
        "from classifier.ticket_assignment import assign_agent_to_ticket\n"
        "out = [assign_agent_to_ticket(dict(text='x', user_email='nobody@example.com', urgency=u, impact=i, severity=s))['assigned_to']\n"
        f"       for u, i, s in itertools.product({list(URGENCY)}, {list(IMPACT)}, {list(SEVERITY)})]\n"
        "print('RESULT' + json.dumps(out))\n"
    )
    runs = [
        subprocess.Popen([sys.executable, "-c", script], cwd=BACKEND_DIR, stdout=subprocess.PIPE, text=True,
                         env={**os.environ, "PYTHONHASHSEED": str(seed)})
        for seed in range(3)
    ]
    results = [json.loads(run.communicate(timeout=60)[0].split("RESULT")[1]) for run in runs]
    assert results[0] == results[1] == results[2]

def test_requester_is_found_whatever_the_capitals():
    """The API lower-cases email domains; the staff sheet says @Company1.com."""
    email = requester("M1")
    assert "@Company1.com" in email
    assert route(email=email)["priority"] == "High"
    assert route(email=email.replace("@Company1.com", "@company1.com"))["priority"] == "High"

def test_unexpected_answers_still_reach_an_agent():
    ticket = route(urgency="Whenever", impact="Site Impact/Department", severity="Critical")
    assert HELP_DESK[ticket["assigned_to"]] == "E1"

####################### SHARING THE WORK #######################

def test_fewest_open_tickets_goes_first():
    busy = {email: 5 for email in SENIOR}
    busy[SENIOR[3]] = 2
    assert route(severity="High", open_tickets=busy)["assigned_to"] == SENIOR[3]
    del busy[SENIOR[1]]  # not in the counts means no open tickets
    assert route(severity="High", open_tickets=busy)["assigned_to"] == SENIOR[1]

def test_a_quiet_junior_is_not_given_a_serious_ticket():
    busy = {email: 50 for email in SENIOR}
    assert HELP_DESK[route(severity="High", open_tickets=busy)["assigned_to"]] in BANDS["High"]

####################### THROUGH THE API ENDPOINT #######################

@pytest.fixture
def create_ticket(monkeypatch):
    """The real endpoint on an in-memory SQLite database, with the BERT model left out."""
    sqlalchemy = pytest.importorskip("sqlalchemy")
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    model = ModuleType("classifier.prediction_utils")
    model.get_category_subcategory_resolutions = lambda text: {}
    monkeypatch.setitem(sys.modules, "classifier.prediction_utils", model)
    from sqlalchemy.orm import sessionmaker
    from app.api.endpoints import classifier as endpoint
    from app.database import Base

    engine = sqlalchemy.create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[endpoint.Employee.__table__, endpoint.Incident.__table__])
    db = sessionmaker(bind=engine)()
    for number, email in enumerate(HELP_DESK):
        db.add(endpoint.Employee(employee_id=f"H{number}", name=email.split("@")[0], email=email))
    db.commit()

    def create(severity="High", **fields):
        request = endpoint.TicketAssignmentRequest(
            text="VPN keeps dropping", user_email="nobody@example.com", impact="One User", urgency="Within 3 days", severity=severity)
        return endpoint.assign_and_create_ticket(request, db)

    create.db, create.Incident = db, endpoint.Incident
    yield create
    db.close()

def test_tickets_are_shared_out(create_ticket):
    agents = [create_ticket().assigned_to_email for _ in range(2 * len(SENIOR))]
    assert sorted(agents) == sorted(SENIOR * 2)

def test_only_open_tickets_count(create_ticket):
    for number, state in enumerate(("Closed", "Resolved", "Cancelled")):
        create_ticket.db.add(create_ticket.Incident(number=f"INC000000{number}", state=state, assigned_to_email=SENIOR[0]))
    create_ticket.db.commit()
    first = create_ticket()
    assert first.assigned_to_email == SENIOR[0] and first.assigned_to_name == SENIOR[0].split("@")[0]
    assert create_ticket().assigned_to_email == SENIOR[1]
