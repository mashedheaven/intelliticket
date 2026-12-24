"""Tests for the pure parts of the Streamlit UI (no Streamlit or backend needed).

Run from SystemCode:  python -m pytest tests/test_chatbot_ui.py
"""

import os
import sys
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser

import pandas as pd
import pytest

CHATBOT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "chatbot")
sys.path.insert(0, CHATBOT_DIR)

import theme  # noqa: E402
import dashboard_data as dd  # noqa: E402

VOID = {"br", "img", "input", "hr", "meta", "link", "path", "circle"}

class TagBalance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        assert self.stack and self.stack[-1] == tag, f"unexpected </{tag}>, open: {self.stack[-3:]}"
        self.stack.pop()

def assert_balanced(markup):
    parser = TagBalance()
    parser.feed(markup)
    assert parser.stack == [], f"unclosed tags: {parser.stack}"
    assert "\n\n" not in markup  # a blank line would end Streamlit's raw-HTML block

####################### THEME #######################

def test_user_text_is_escaped():
    out = theme.user_message("<script>alert(1)</script>")
    assert "<script>" not in out and "&lt;script&gt;" in out

def test_md_inline_keeps_bold_and_code_only():
    out = theme.md_inline("Ticket `INC1` for **Daniel** <b>x</b>")
    assert "<strong" in out and "<code" in out and "&lt;b&gt;" in out

def test_newlines_cannot_end_the_html_block():
    for out in (theme.user_message("log:\n\n# Heading\n![x](http://example.org/a.png)"), theme.esc("a\r\n\r\nb"),
                theme.status_card({"short_description": "a\n\n![x](http://example.org/a.png)"})):
        assert "\n" not in out
    assert "a<br><br>b" in theme.user_message("a\n\nb")

def test_md_inline_links():
    out = theme.md_inline("Open [Icinga](https://icinga.example.com/host?a=1&b=2) now")
    assert 'href="https://icinga.example.com/host?a=1&amp;b=2"' in out and ">Icinga</a>" in out
    assert "<a " not in theme.md_inline("[x](javascript:alert(1))")
    assert 'onmouseover="' not in theme.md_inline('[x](https://a.com/"onmouseover="alert(1))')

def test_md_inline_drops_unclosed_code_marker():
    assert theme.md_inline("run the command `ping") == "run the command ping"

def test_no_match_labels_are_not_shown():
    assert theme.label_or_none("No matching category or subcategory found.") is None
    assert theme.label_or_none("Network") == "Network"
    assert theme.classified_line("No matching category or subcategory found.", None) == ""

def test_parse_resolution_with_sentences():
    fix = theme.parse_resolution(
        "1. **Check Permissions**: Ensure that the user has access. This can be done on the drive."
    )
    assert fix["title"] == "Check Permissions"
    assert fix["steps"] == ["Ensure that the user has access.", "This can be done on the drive."]

def test_parse_resolution_with_bullets():
    fix = theme.parse_resolution("2. **Ping the Host**: - Open a terminal - Run ping against the host")
    assert fix["title"] == "Ping the Host"
    assert fix["steps"] == ["Open a terminal", "Run ping against the host"]

def test_parse_resolution_plain_text():
    fix = theme.parse_resolution("No matching resolution found.")
    assert fix["title"] == "Try this fix"
    assert fix["steps"] == ["No matching resolution found."]

def test_initials_and_first_name():
    assert theme.initials("Daniel Koh") == "DK"
    assert theme.initials("priya.nair") == "PN"
    assert theme.initials("") == "?"
    assert theme.first_name("Daniel Koh") == "Daniel"

def test_state_tones():
    assert theme.state_tone("In Progress") == "orange"
    assert theme.state_tone("Pending") == "teal"
    assert theme.state_tone("Resolved") == "teal"
    assert theme.state_tone("Cancelled") == "grey"

def test_time_helpers():
    now = datetime(2026, 12, 18, 11, 42, tzinfo=timezone.utc)
    assert theme.time_ago("2026-12-18T09:42:00+00:00", now) == "2 hours ago"
    assert theme.format_when("2026-12-18T09:42:00") == "18 Dec 2026, 09:42"
    assert theme.format_when(None) == "Not recorded"

def test_time_ago_reads_backend_times_as_local():
    """The backend writes datetime.now() with no offset."""
    stamp = (datetime.now() - timedelta(minutes=5)).isoformat()
    assert theme.time_ago(stamp) == "5 minutes ago"

def test_ticket_id_detection():
    assert theme.looks_like_ticket_id("INC2116204")
    assert not theme.looks_like_ticket_id("my laptop is broken")

def test_email_detection():
    assert theme.looks_like_email(" priya.nair@example.com ")
    for text in ("priya", "priya@example", "priya nair@example.com", "a@b@example.com", ""):
        assert not theme.looks_like_email(text)

def test_greeting():
    assert theme.greeting(datetime(2026, 1, 1, 9)) == "Good morning"
    assert theme.greeting(datetime(2026, 1, 1, 20)) == "Good evening"

STATUS = {
    "number": "INC2116204", "short_description": "Outlook keeps asking for my password", "state": "In progress",
    "requester_email": "priya@example.com", "assigned_to_name": "Daniel Koh", "assigned_to_email": "daniel@example.com",
    "classified_category": "Software", "classified_sub_category": "Email client", "priority": "3 - Moderate",
    "created_at": "2026-12-18T09:42:00", "updated_at": "2026-12-18T09:42:00",
}

@pytest.mark.parametrize("spec", [
    {"type": "status", "data": STATUS},
    {"type": "status", "data": {}},
    {"type": "suggestion", "data": {"resolution": "1. **Reconnect**: Quit the client. Reopen it.", "position": 1,
                                    "total": 3, "category": "Network", "subcategory": "VPN", "show_class": True}},
    {"type": "suggestion", "data": {"resolution": "1. **Look**: See [the page](https://example.com) and run `ping", "position": 10, "total": 10}},
    {"type": "classified", "data": {"category": "Network", "subcategory": "VPN"}},
    {"type": "resolved", "data": {"number": "INC2117731", "category": "Network", "subcategory": "VPN", "suggestion_no": 1}},
    {"type": "assigned", "data": {"ticket": {"number": "INC2117732", "assigned_to_name": "Daniel Koh",
                                             "assigned_to_email": "daniel@example.com"},
                                  "category": "Network", "subcategory": "VPN", "urgency": "Today",
                                  "impact": "One User", "severity": "Medium"}},
])
def test_cards_render_balanced_html(spec):
    markup = theme.bot_message("Here you go", theme.render_card(spec))
    assert_balanced(markup)

def test_status_card_content():
    markup = theme.status_card(STATUS)
    for text in ("INC2116204", "Daniel Koh", "Email client", "18 Dec 2026, 09:42", "Daniel Koh by email"):
        assert text in markup

def test_status_card_for_a_closed_unassigned_ticket():
    markup = theme.status_card({"number": "INC1", "state": "Closed"})
    assert "Not assigned yet" not in markup and "by email" not in markup

def test_unknown_card_is_empty():
    assert theme.render_card({"type": "nope"}) == ""
    assert theme.render_card(None) == ""

def test_layout_pieces_balanced():
    for markup in (theme.welcome_hero(), theme.choice_tile("A", "B", theme.ICON_SEARCH), theme.brand_block(),
                   theme.nav_item(theme.ICON_CHAT, "Assistant", True), theme.service_card(True),
                   theme.service_card(False), theme.page_header("Service assistant", "How can we help?")):
        assert_balanced(markup)

####################### DASHBOARD DATA #######################

def test_pretty_topic():
    assert dd.pretty_topic("0_ready_not_node_infrastructure") == "Ready not node infrastructure"
    assert dd.priority_name("3 - Moderate") == "3 · Moderate"

def test_topic_rows_top_n_and_width():
    df = pd.DataFrame({"Topic ID": range(12), "Incident Count": range(100, 112),
                       "Topic Description": [f"{i}_topic_{i}" for i in range(12)], "Percentage": [1.0] * 12})
    rows = dd.topic_rows(df)
    assert len(rows) == 10 and rows[0]["count"] == 111 and rows[0]["width"] == 100

def test_topics_with_the_same_words_are_told_apart():
    df = pd.DataFrame({"Topic ID": [1, 7, 9], "Incident Count": [5, 4, 3],
                       "Topic Description": ["1_slow_disk", "7_slow_disk", "9_eks_aws"], "Percentage": [1.0] * 3})
    assert [r["name"] for r in dd.topic_rows(df)] == ["Slow disk (topic 1)", "Slow disk (topic 7)", "Eks aws"]

def test_heatmap_uses_the_whole_colour_range():
    """Near-even data should still show where the quiet and busy slots are."""
    df = pd.DataFrame([{"Hour": h, "Weekday": d} for d in range(7) for h in range(0, 24, 2) for _ in range(100)] + [{"Hour": 8, "Weekday": 2}])
    grid = dd.heatmap_grid(df)
    assert dd.heatmap_range(grid) == (100, 101)
    assert grid[2]["cells"][4]["level"] == 1 and grid[0]["cells"][0]["level"] == 0

def test_heatmap_grid_shape_and_peak():
    df = pd.DataFrame({"Hour": [8, 9, 9, 23], "Weekday": [0, 0, 0, 6]})
    grid = dd.heatmap_grid(df)
    assert [r["day"] for r in grid] == dd.DAYS
    assert all(len(r["cells"]) == 12 for r in grid)
    assert grid[0]["cells"][4]["count"] == 3 and grid[0]["cells"][4]["level"] == 1
    assert grid[6]["cells"][11]["count"] == 1

def test_agent_rows_maps_numeric_risk():
    df = pd.DataFrame({"Agent": ["A", "Agent24"], "Ticket Count": [10, 20], "Burnout Risk": [0, 1]})
    rows = dd.agent_rows(df)
    assert rows[0] == {"name": "Agent 24", "count": 20, "width": 100.0, "risk": "High"}
    assert rows[1]["risk"] == "Low"

def test_sla_rows_use_each_priority_target():
    df = pd.DataFrame({
        "Priority": ["1 - Critical", "1 - Critical", "4 - Low"],
        "SLA Hours": [4, 4, 120],
        "Predicted Resolution Time (Hours)": [5, 5, 60],
        "Actual Resolution Time (Hours)": [2, 4, 90],
    })
    rows = dd.sla_rows(df)
    critical, low = rows
    assert critical["predicted_pct"] == pytest.approx(125) and critical["predicted_over"]
    assert critical["actual_pct"] == pytest.approx(75) and not critical["actual_over"]
    assert low["actual_pct"] == pytest.approx(75) and not (low["actual_over"] or low["predicted_over"])
    assert critical["target_at"] == pytest.approx(100 / 140 * 100)

def test_rating_summary():
    df = pd.DataFrame({"Satisfaction Rating": ["5 stars", "5 stars", "1 star", "3 stars"]})
    s = dd.rating_summary(df)
    assert s["total"] == 4 and s["average"] == pytest.approx(3.5)
    assert [r["label"] for r in s["rows"]] == dd.RATING_ORDER

def test_dashboard_on_shipped_csvs():
    """The real exports should shape cleanly; this guards against column renames."""
    read = lambda name, **kw: pd.read_csv(os.path.join(CHATBOT_DIR, name), **kw)
    topic_df, temporal_df = read("incident_topics.csv"), read("temporal_clusters.csv")
    burnout_df, resolution_df = read("agent_burnout_predictions.csv"), read("resolution_time_with_priority.csv")
    sat_df = read("customer_feedback_sentiment.csv", usecols=["Satisfaction Rating"])

    sla = dd.sla_rows(resolution_df)
    tiles = dd.kpi_tiles(topic_df, resolution_df, burnout_df, sla)
    assert tiles[0]["value"] == f"{len(resolution_df):,}"
    assert len(dd.topic_rows(topic_df)) == 10
    assert len(dd.cluster_summaries(temporal_df)) == temporal_df["Temporal Cluster Label"].nunique()
    assert sum(c["count"] for r in dd.heatmap_grid(temporal_df) for c in r["cells"]) == len(temporal_df)
    assert dd.rating_summary(sat_df)["total"] > 0
