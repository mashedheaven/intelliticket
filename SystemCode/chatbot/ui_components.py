from copy import copy
import streamlit as st
import time
import uuid
import requests
import theme
from services import API_URL

####################### SESSION #######################

SESSION_DEFAULTS = {
    "messages": [],
    "step": 0,
    "screen": "welcome",
    "user_choice": None,
    "resolutions": [],
    "resolution_index": 0,
    "issue_text": "",
    "ticket_number": None,
    "category": "",
    "subcategory": "",
    "buttons_shown": True,
    "resolution_feedback_given": False,
    "resolution_buttons_shown": True,
    "user_email": "",
    "urgency_level": "",
    "people_impacted": None,
    "severity": "",
    "ticket_request": {},
}

def init_session():
    for k, v in SESSION_DEFAULTS.items():
        if k not in st.session_state:
            st.session_state[k] = copy(v)
    if "session_id" not in st.session_state:
        st.session_state.session_id = uuid.uuid4().hex[:4].upper()
    if "view" not in st.session_state:
        st.session_state.view = "Chatbot"

def reset_conversation():
    for k, v in SESSION_DEFAULTS.items():
        st.session_state[k] = copy(v)
    st.session_state.session_id = uuid.uuid4().hex[:4].upper()

####################### STYLING #######################

def inject_chatbot_css(view="Chatbot"):
    page_css = theme.DASHBOARD_CSS if view == "Dashboard" else theme.CHAT_CSS
    st.markdown(f"<style>{theme.BASE_CSS}{page_css}</style>", unsafe_allow_html=True)

####################### SIDEBAR #######################

@st.cache_data(ttl=30, show_spinner=False)
def service_online():
    try:
        return requests.get(f"{API_URL}/health", timeout=1.5).status_code == 200
    except Exception:
        return False

def render_sidebar():
    with st.sidebar:
        st.markdown(theme.brand_block(), unsafe_allow_html=True)
        for key, icon, label, view in (
            ("nav_chat", theme.ICON_CHAT, "Assistant", "Chatbot"),
            ("nav_dash", theme.ICON_CHART, "Dashboard", "Dashboard"),
        ):
            with st.container(key=key):
                st.markdown(theme.nav_item(icon, label, st.session_state.view == view), unsafe_allow_html=True)
                if st.button(label, key=f"{key}_btn") and st.session_state.view != view:
                    st.session_state.view = view
                    st.rerun()
        st.markdown(theme.service_card(service_online()), unsafe_allow_html=True)
    return st.session_state.view

####################### HEADER #######################

SCREEN_TITLES = {
    "welcome": "How can we help?",
    "status": "Ticket status",
    "submit": "Submit an issue",
    "resolved": "Issue resolved",
    "contact": "Contact an agent",
    "created": "Ticket created",
}

def render_header():
    title = SCREEN_TITLES.get(st.session_state.screen, SCREEN_TITLES["welcome"])
    with st.container(key="chat_header", horizontal=True, vertical_alignment="center"):
        st.markdown(theme.page_header("Service assistant", title), unsafe_allow_html=True)
        st.markdown(theme.session_chip(st.session_state.session_id), unsafe_allow_html=True, width="content")
        if st.button("New conversation", key="new_conversation", icon=":material/add:"):
            reset_conversation()
            st.rerun()
    st.markdown(f'<div style="border-bottom: {theme.DIVIDER}; margin-bottom: 8px"></div>', unsafe_allow_html=True)

####################### MESSAGES #######################

def bot_say(message, card=None, then=None, delay=0.03):
    """Stream a bot bubble word by word, then settle it with its card (if any). `then` is said right after it."""
    bubbles = [{"role": "assistant", "content": message, "card": card}]
    if then:
        bubbles.append({"role": "assistant", "content": then, "card": None})
    # Save first: if the user clicks something mid-sentence, the rerun still has everything.
    st.session_state.messages.extend(bubbles)
    for bubble in bubbles:
        placeholder = st.empty()
        shown = ""
        for chunk in bubble["content"].split():
            shown += chunk + " "
            placeholder.markdown(theme.bot_message(shown + "▌"), unsafe_allow_html=True)
            time.sleep(delay)
        placeholder.markdown(theme.bot_message(bubble["content"], theme.render_card(bubble["card"])), unsafe_allow_html=True)

def user_say(message, mono=False):
    st.session_state.messages.append({"role": "user", "content": message, "mono": mono})
    st.markdown(theme.user_message(message, mono), unsafe_allow_html=True)

def display_chat_history():
    if st.session_state.screen == "welcome" and len(st.session_state.messages) <= 1:
        st.markdown(theme.welcome_hero(), unsafe_allow_html=True)
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            html = theme.user_message(msg["content"], msg.get("mono", False))
        else:
            html = theme.bot_message(msg["content"], theme.render_card(msg.get("card")))
        st.markdown(html, unsafe_allow_html=True)

####################### CHOICES #######################

def render_choice_tiles(on_pick):
    """The two big cards on the welcome screen. The whole tile is the button."""
    tiles = (
        ("choice_status", "Check Ticket Status", "Check ticket status",
         "Look up an incident with its ticket ID and see who's on it.", theme.ICON_SEARCH),
        ("choice_submit", "Submit an Issue", "Submit an issue",
         "Describe the problem. We'll suggest fixes before raising a ticket.", theme.ICON_WRITE),
    )
    with st.container(key="chat_actions_welcome"):
        cols = st.columns(2)
        for col, (key, choice, title, desc, icon) in zip(cols, tiles):
            with col, st.container(key=key):
                st.markdown(theme.choice_tile(title, desc, icon), unsafe_allow_html=True)
                if st.button(title, key=f"{key}_btn"):
                    on_pick(choice)
        st.markdown(
            f'<p style="margin: 0; font-size: 13px; color: {theme.TEXT_MUTED}">'
            f"You'll see suggested fixes first. If none of them work, we'll raise a ticket for you.</p>",
            unsafe_allow_html=True,
        )

def render_again_chips(on_pick):
    with st.container(key="chat_actions_again", horizontal=True):
        if st.button("Check ticket status", key="again_status"):
            on_pick("Check Ticket Status")
        if st.button("Submit an issue", key="again_submit"):
            on_pick("Submit an Issue")

####################### INPUT #######################

def should_disable_chat_input():
    # These steps are answered with buttons; anything typed here would be ignored.
    return st.session_state.step in (0, 3, 4, 6, 9)

def get_chat_placeholder():
    step = st.session_state.step
    if step in (0, 4):
        return "Pick an option above to continue"
    if step in (1, 2):
        return "Ticket ID, e.g. INC2225143" if st.session_state.user_choice == "Check Ticket Status" else "Describe what's going wrong..."
    if step == 3:
        return "Answer the question above to continue"
    if step == 5:
        return "Your work email"
    if step in (6, 9):
        return "Choose the options above to continue"
    if step == 10:
        return "Type your feedback here..."
    return "Type your message..."
