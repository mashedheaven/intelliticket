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

import state_handlers  # noqa: E402
import theme  # noqa: E402
import ui_components  # noqa: E402

TICKET = {
    "number": "INC2225143", "short_description": "Phone not working", "state": "Work In Progress", "priority": "4 - Low",
    "classified_category": "Access & Connectivity", "created_at": "2025-04-24T01:12:49", "updated_at": "2025-04-24T01:12:49",
}
FIXES = ["1. **Restart the client**: Quit it. Open it again.", "2. **Check the VPN**: - Open settings - Reconnect"]
NO_MATCH = "No matching category or subcategory found."

class FakeBackend:
    """Stands in for the FastAPI service. Set `down`, `classified`, `create_status` or `comment_status` to change how it behaves."""

    def __init__(self):
        self.calls = []
        self.down = False
        self.classified = {"category": "Network", "subCategory": "VPN", "resolutions": FIXES}
        self.create_status = 200
        self.comment_status = 200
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
        if method == "POST" and path == "/comments/":
            return self.reply(self.comment_status, {"id": 1})
        return self.reply(404, {"detail": "Incident not found"})

    @staticmethod
    def reply(status, body):
        return SimpleNamespace(status_code=status, json=lambda: body)

    def sent_to(self, address):
        return [body for method, path, body in self.calls if method == "POST" and path == address]

    def created(self):
        return self.sent_to("/classifier/assign-and-create-ticket")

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

def test_issue_fixed_by_second_suggestion(app, backend):
    report_issue(app)
    page = text_of(app)
    assert "Classified as Network › VPN" in page and "Suggested fix 1 of 2" in page and "Restart the client" in page
    click(app, "fix_no")
    assert "Suggested fix 2 of 2" in text_of(app)
    click(app, "fix_yes")
    page = text_of(app)
    assert "Your issue has been resolved" in page and "INC2225900" in page and "Suggested fix 2 did it" in page
    assert "again_submit" in keys(app)
    assert backend.sent_to("/incidents/") == [{
        "state": "Resolved", "short_description": "VPN keeps dropping", "description": "VPN keeps dropping",
        "classified_category": "Network", "classified_sub_category": "VPN", "resolution_notes": FIXES[1],
    }]

def test_long_solved_issue_gets_a_short_title(app, backend):
    text = "The VPN client says it is connected, but every page in the browser times out. " * 5
    report_issue(app, text)
    click(app, "fix_yes")
    [ticket] = backend.sent_to("/incidents/")
    assert ticket["description"].strip() == text.strip() and len(ticket["short_description"]) == 100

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
    assert backend.sent_to("/comments/") == [{
        "ticket_id": "INC2225901", "author": "priya@example.com", "type": "Additional comment",
        "comment": "Chatbot feedback: Great help",
    }]

def test_feedback_that_could_not_be_saved(app, backend):
    triage(reach_triage(app))
    backend.comment_status = 503
    say(app, "Great help")
    page = text_of(app)
    assert "I couldn't save your feedback just now" in page and "again_status" in keys(app)

def test_urgency_has_a_choice_for_things_that_can_wait(app, backend):
    """The backend counts it as low. Without it, every ticket is at least medium and the E1 agents never get one."""
    reach_triage(app)
    for key in ("urgency_level_Within a week", "people_impacted_One User", "severity_Low", "create_ticket"):
        click(app, key)
    assert backend.created()[0]["urgency"] == "Within a week"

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
    assert backend.created()[0]["label"] is None and backend.created()[0]["sublabel"] is None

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

def test_quick_taps_on_the_triage_card(app, backend):
    """On a busy computer several taps can arrive before the page is drawn again. All of them count."""
    reach_triage(app)
    for key in ("urgency_level_Within 3 days", "people_impacted_Department", "severity_Low"):
        app.button(key=key).click()
    assert "Within 3 days · Department · Low severity" in text_of(check(app.run()))

def test_create_ticket_and_leave_at_once(app, backend):
    reach_triage(app)
    for key in ("urgency_level_Today", "people_impacted_One User", "severity_Medium"):
        click(app, key)
    app.button(key="create_ticket").click()
    click(app, "nav_dash_btn")
    click(app, "nav_chat_btn")
    assert "INC2225901" in text_of(app) and len(backend.created()) == 1

class Interrupted(Exception):
    pass

class Session:
    """A chat that is ready to send its ticket. Streamlit can stop the run whenever its session is used; this one does so once."""

    def __init__(self, stop_at=None):
        self.values = {
            "issue_text": "VPN keeps dropping", "category": "Network", "subcategory": "VPN", "user_email": "priya@example.com",
            "urgency_level": "Today", "people_impacted": "One User", "severity": "Low", "messages": [], "ticket_request": {}, "step": 6,
        }
        self.uses_left = stop_at

    def __getattr__(self, name):
        if self.uses_left is not None:
            self.uses_left -= 1
            if self.uses_left == 0:
                raise Interrupted
        return self.values[name]

def test_double_click_creates_one_ticket(backend, monkeypatch):
    """Depending on the Streamlit version, the second click comes while the ticket is being created or after that."""
    chat = Session()
    monkeypatch.setattr(state_handlers, "st", SimpleNamespace(session_state=chat))
    state_handlers.send_ticket()
    state_handlers.send_ticket()
    assert chat.ticket_request["sent"].result()[0]
    chat.values["step"] = 10
    chat.ticket_request.clear()
    state_handlers.send_ticket()
    assert not chat.ticket_request and len(backend.created()) == 1 and len(chat.messages) == 1

def test_sending_a_ticket_is_all_or_nothing(backend, monkeypatch):
    """If a click elsewhere stops the run halfway, no ticket may exist that the chat does not know about."""
    stopped = 0
    for stop_at in range(1, 30):
        chat = Session(stop_at)
        monkeypatch.setattr(state_handlers, "st", SimpleNamespace(session_state=chat))
        backend.calls.clear()
        try:
            state_handlers.send_ticket()
        except Interrupted:
            stopped += 1
            assert not chat.values["ticket_request"] and not chat.values["messages"] and not backend.created()
        else:
            assert chat.values["ticket_request"]["sent"].result()[0] and len(chat.values["messages"]) == len(backend.created()) == 1
    assert 0 < stopped < 29

@pytest.mark.parametrize("step", [6, 9])
def test_leaving_while_the_ticket_is_being_created(app, backend, step):
    """Opening the dashboard mid-request stops that run. Coming back must use the same request, not send another."""
    reach_triage(app)
    for key in ("urgency_level_Today", "people_impacted_One User", "severity_Medium"):
        click(app, key)
    already_sent = Future()
    already_sent.set_result((True, {"number": "INC2225950", "state": "Pending", "assigned_to_name": "Daniel Koh"}))
    app.session_state["ticket_request"] = {"sent": already_sent}
    app.session_state["step"] = step
    check(app.run())
    assert "INC2225950" in text_of(app) and backend.created() == []

def test_clicking_away_mid_sentence_keeps_the_next_question(app, monkeypatch):
    """Any click stops the message that is being typed out. The question after it must still be asked."""
    def interrupt(key):
        with monkeypatch.context() as patch:
            patch.setattr(ui_components, "time", SimpleNamespace(sleep=lambda s: st.stop()))
            click(app, key)
        return text_of(check(app.run()))

    click(report_issue(app), "fix_no")
    assert interrupt("fix_no").count("Please enter your email") == 1
    say(app, "priya@example.com")
    for key in ("urgency_level_Today", "people_impacted_One User", "severity_Medium"):
        click(app, key)
    page = interrupt("create_ticket")
    assert page.count("Your ticket has been created") == 1 and page.count("Please provide your feedback") == 1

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
