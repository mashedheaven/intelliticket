"""Runs the real Streamlit app through every chat path, with only the backend's HTTP calls faked.

Run from SystemCode:  python -m pytest tests/test_chatbot_flow.py
"""

import html
import os
import re
import sys
from concurrent.futures import Future
from types import SimpleNamespace

import pytest
import requests
import streamlit as st
from streamlit.testing.v1 import AppTest

CHATBOT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "chatbot")
sys.path.insert(0, CHATBOT_DIR)

import theme  # noqa: E402
import ui_components  # noqa: E402

TICKET = {
    "number": "INC2225143", "short_description": "Phone not working", "state": "Work In Progress", "priority": "4 - Low",
    "classified_category": "Access & Connectivity", "created_at": "2025-04-24T01:12:49", "updated_at": "2025-04-24T01:12:49",
}
FIXES = ["1. **Restart the client**: Quit it. Open it again.", "2. **Check the VPN**: - Open settings - Reconnect"]
NO_MATCH = "No matching category or subcategory found."

class FakeBackend:
    """Stands in for the FastAPI service. Set `down`, `classified` or `create_status` to change how it behaves."""

    def __init__(self):
        self.calls = []
        self.down = False
        self.classified = {"category": "Network", "subCategory": "VPN", "resolutions": FIXES}
        self.create_status = 200
        self.agent = "Daniel Koh"

    def request(self, method, url, json=None, **kwargs):
        path = url.split(":8000", 1)[1]
        self.calls.append((method, path, json))
        if self.down:
            raise requests.ConnectionError("refused")
        if path == "/health":
            return self.reply(200, {"status": "healthy"})
        if path.startswith("/employees"):
            return self.reply(200, [{"name": "Priya Nair", "email": "Priya@Example.com"}])
        if path == "/incidents/INC2225143":
            return self.reply(200, TICKET)
        if method == "POST" and path == "/incidents/":
            return self.reply(200, {"number": "INC2225900"})
        if path == "/classifier/getCategorySubCategoryResolution":
            return self.reply(200, self.classified)
        if path == "/classifier/assign-and-create-ticket":
            return self.reply(self.create_status, {
                "number": "INC2225901", "state": "Pending", "assigned_to_name": self.agent, "assigned_to_email": "agent@example.com",
            })
        return self.reply(404, {"detail": "Incident not found"})

    @staticmethod
    def reply(status, body):
        return SimpleNamespace(status_code=status, json=lambda: body)

    def created(self):
        return [body for _, path, body in self.calls if path == "/classifier/assign-and-create-ticket"]

@pytest.fixture
def backend(monkeypatch):
    fake = FakeBackend()
    monkeypatch.setattr(requests, "request", fake.request)
    monkeypatch.setattr(requests, "get", lambda *a, **k: fake.request("GET", a[0]))
    monkeypatch.setattr(ui_components, "time", SimpleNamespace(sleep=lambda s: None))  # no typing delay
    st.cache_data.clear()
    return fake

@pytest.fixture
def app(backend):
    return check(AppTest.from_file(os.path.join(CHATBOT_DIR, "chatbot2.py"), default_timeout=30).run())

####################### HELPERS #######################

def check(at):
    assert not at.exception, [e.value for e in at.exception]
    return at

def click(at, key):
    return check(at.button(key=key).click().run())

def say(at, text):
    assert not at.chat_input[0].disabled
    return check(at.chat_input[0].set_value(text).run())

def text_of(at):
    """Everything on the page as plain text, without the stylesheet."""
    markup = " ".join(m.value for m in at.markdown if "<style>" not in m.value)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup)))

def keys(at):
    return {b.key for b in at.button}

def report_issue(at, text="VPN keeps dropping"):
    return say(click(at, "choice_submit_btn"), text)

def reach_triage(at):
    report_issue(at)
    click(click(at, "fix_no"), "fix_no")
    return say(at, "priya@example.com")

def triage(at):
    for key in ("urgency_level_Today", "people_impacted_One User", "severity_Medium"):
        click(at, key)
    return click(at, "create_ticket")

####################### TICKET STATUS #######################

def test_welcome_offers_both_choices(app):
    assert {"choice_status_btn", "choice_submit_btn", "nav_chat_btn", "nav_dash_btn"} <= keys(app)
    assert app.chat_input[0].disabled
    assert "Hi there!" in text_of(app)

def test_every_overlay_rule_has_its_button(app):
    """The tiles are only clickable if the CSS targets the button's own wrapper, found by its key."""
    for key in ("choice_status", "choice_submit", "nav_chat", "nav_dash"):
        assert f".st-key-{key} .st-key-{key}_btn {{ position: absolute" in theme.BASE_CSS
        assert f"{key}_btn" in keys(app)

def test_status_lookup_ignores_case_and_spaces(app, backend):
    say(click(app, "choice_status_btn"), "  inc2225143 ")
    assert ("GET", "/incidents/INC2225143", None) in backend.calls
    page = text_of(app)
    assert "Phone not working" in page and "Work In Progress" in page and "Not assigned yet" in page
    assert {"again_status", "again_submit"} <= keys(app) and app.chat_input[0].disabled

def test_unknown_ticket_can_be_retyped(app):
    say(click(app, "choice_status_btn"), "INC0000000")
    assert "I can't find a ticket with the ID INC0000000" in text_of(app)
    say(app, "INC2225143")
    assert "Phone not working" in text_of(app)

@pytest.mark.parametrize("typed", ["?", "..", "../employees", "#", "/"])
def test_odd_ticket_ids_never_reach_another_endpoint(app, backend, typed):
    say(click(app, "choice_status_btn"), typed)
    assert "I can't find a ticket" in text_of(app)
    lookups = [path for method, path, _ in backend.calls if path != "/health"]
    assert all(re.fullmatch(r"/incidents/[^/?#]+", path) for path in lookups)

####################### SUBMIT AN ISSUE #######################

def test_issue_fixed_by_second_suggestion(app):
    report_issue(app)
    page = text_of(app)
    assert "Classified as Network › VPN" in page and "Suggested fix 1 of 2" in page and "Restart the client" in page
    click(app, "fix_no")
    assert "Suggested fix 2 of 2" in text_of(app)
    click(app, "fix_yes")
    page = text_of(app)
    assert "Your issue has been resolved" in page and "INC2225900" in page and "Suggested fix 2 did it" in page
    assert "again_submit" in keys(app)

def test_full_path_to_a_ticket(app, backend):
    reach_triage(app)
    assert "Hi, Priya!" in text_of(app)
    assert app.button(key="create_ticket").disabled
    triage(app)
    assert backend.created() == [{
        "text": "VPN keeps dropping", "label": "Network", "sublabel": "VPN", "user_email": "priya@example.com",
        "impact": "One User", "urgency": "Today", "severity": "Medium", "state": "Pending",
    }]
    page = text_of(app)
    assert "assigned to Daniel Koh" in page and "INC2225901" in page
    say(app, "Great help")
    assert "Thank you for your feedback" in text_of(app) and "again_status" in keys(app)

def test_second_issue_starts_with_a_clean_triage_card(app):
    triage(reach_triage(app))
    say(app, "ok")
    click(app, "again_submit")
    say(app, "Another issue")
    click(click(app, "fix_no"), "fix_no")
    say(app, "priya@example.com")
    assert app.button(key="create_ticket").disabled

def test_no_match_goes_straight_to_an_agent(app, backend):
    backend.classified = {"category": NO_MATCH, "subCategory": NO_MATCH, "resolutions": ["No matching resolution found."]}
    report_issue(app)
    page = text_of(app)
    assert "I don't have a suggested fix" in page and "enter your email" in page
    assert "No matching" not in page and "fix_yes" not in keys(app)
    triage(say(app, "priya@example.com"))
    assert "No matching" not in text_of(app)

def test_bad_email_is_asked_for_again(app):
    report_issue(app)
    click(click(app, "fix_no"), "fix_no")
    say(app, "not an email")
    assert "doesn't look like an email address" in text_of(app)
    say(app, "priya@example.com")
    assert "Help us prioritise it" in text_of(app)

def test_ticket_without_a_named_agent(app, backend):
    backend.agent = None
    triage(reach_triage(app))
    page = text_of(app)
    assert "sent to the support team" in page and "None" not in page

def test_leaving_while_the_ticket_is_being_created(app, backend):
    """Opening the dashboard mid-request stops that run. Coming back must use the same request, not send another."""
    reach_triage(app)
    for key in ("urgency_level_Today", "people_impacted_One User", "severity_Medium"):
        click(app, key)
    already_sent = Future()
    already_sent.set_result((True, {"number": "INC2225950", "state": "Pending", "assigned_to_name": "Daniel Koh"}))
    app.session_state["ticket_request"] = already_sent
    app.session_state["step"] = 9
    check(app.run())
    assert "INC2225950" in text_of(app) and backend.created() == []

def test_pasted_log_stays_inside_the_bubble(app):
    report_issue(app, "Crash\n\n# Heading\n\n![x](http://example.org/a.png) <img src=x>")
    bubble = next(m.value for m in app.markdown if "Crash" in m.value)
    assert "\n" not in bubble and "<img" not in bubble

####################### WHEN THE BACKEND MISBEHAVES #######################

@pytest.mark.parametrize("tile, typed", [("choice_status_btn", "INC2225143"), ("choice_submit_btn", "VPN keeps dropping")])
def test_backend_down(app, backend, tile, typed):
    backend.down = True
    say(click(app, tile), typed)
    assert "isn't answering right now" in text_of(app)
    assert "again_status" in keys(app)

def test_failed_ticket_keeps_the_answers(app, backend):
    reach_triage(app)
    backend.create_status = 500
    triage(app)
    assert "I couldn't create your ticket" in text_of(app)
    backend.create_status = 200
    click(app, "create_ticket")
    assert "INC2225901" in text_of(app) and len(backend.created()) == 2

def test_email_rejected_by_the_backend(app, backend):
    reach_triage(app)
    backend.create_status = 422
    triage(app)
    assert "didn't accept priya@example.com" in text_of(app)
    backend.create_status = 200
    say(app, "priya.nair@example.com")
    click(app, "create_ticket")  # the three answers are still picked
    assert backend.created()[-1]["user_email"] == "priya.nair@example.com"

####################### EVERYTHING ELSE #######################

def test_new_conversation_resets(app):
    reach_triage(app)
    click(app, "new_conversation")
    page = text_of(app)
    assert "How can we help?" in page and "VPN keeps dropping" not in page and "choice_status_btn" in keys(app)

def test_dashboard_and_back_keeps_the_conversation(app):
    report_issue(app)
    click(app, "nav_dash_btn")
    page = text_of(app)
    for heading in ("Incident analysis", "Top 10 incident topics", "When incidents happen", "Agent burnout risk",
                    "Resolution time against SLA", "Customer satisfaction"):
        assert heading in page
    click(app, "nav_chat_btn")
    assert "Suggested fix 1 of 2" in text_of(app)

def test_sidebar_shows_backend_status(backend):
    backend.down = True
    at = AppTest.from_file(os.path.join(CHATBOT_DIR, "chatbot2.py"), default_timeout=30).run()
    assert "Service offline" in text_of(check(at))
