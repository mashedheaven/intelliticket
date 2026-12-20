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
    "category": "",
    "subcategory": "",
    "buttons_shown": True,
    "resolution_feedback_given": False,
    "resolution_buttons_shown": True,
    "user_email": "",
    "urgency_level": "",
    "people_impacted": None,
    "severity": "",
}

def init_session():
    for k, v in SESSION_DEFAULTS.items():
        if k not in st.session_state:
            st.session_state[k] = list(v) if isinstance(v, list) else v
    if "session_id" not in st.session_state:
        st.session_state.session_id = uuid.uuid4().hex[:4].upper()
    if "view" not in st.session_state:
        st.session_state.view = "Chatbot"

def reset_conversation():
    for k, v in SESSION_DEFAULTS.items():
        st.session_state[k] = list(v) if isinstance(v, list) else v
    st.session_state.session_id = uuid.uuid4().hex[:4].upper()

def keyed_container(key, **kwargs):
    """st.container with a CSS hook. Older Streamlit has no `key`, so fall back quietly."""
    try:
        return st.container(key=key, **kwargs)
    except TypeError:
        return st.container(**kwargs)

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
            with keyed_container(key):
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
    left, right = st.columns([3, 2])
    with left:
        st.markdown(theme.page_header("Service assistant", title), unsafe_allow_html=True)
    with right:
        chip, button = st.columns([1, 1.5])
        chip.markdown(
            f'<div style="padding-top: 8px; text-align: right">{theme.session_chip(st.session_state.session_id)}</div>',
            unsafe_allow_html=True,
        )
        if button.button("+ New conversation", key="new_conversation"):
            reset_conversation()
            st.rerun()
    st.markdown(f'<div style="border-bottom: {theme.DIVIDER}; margin: 4px 0 24px"></div>', unsafe_allow_html=True)

####################### MESSAGES #######################

def bot_say(message, card=None, delay=0.03):
    """Stream a bot bubble word by word, then settle it with its card (if any)."""
    extra = theme.render_card(card)
    placeholder = st.empty()
    shown = ""
    for chunk in message.split():
        shown += chunk + " "
        placeholder.markdown(theme.bot_message(shown + "▌"), unsafe_allow_html=True)
        time.sleep(delay)
    placeholder.markdown(theme.bot_message(message, extra), unsafe_allow_html=True)
    st.session_state.messages.append({"role": "assistant", "content": message, "card": card})

def user_say(message, mono=False):
    st.markdown(theme.user_message(message, mono), unsafe_allow_html=True)
    st.session_state.messages.append({"role": "user", "content": message, "mono": mono})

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
    with keyed_container("chat_actions_welcome"):
        cols = st.columns(2)
        for col, (key, choice, title, desc, icon) in zip(cols, tiles):
            with col, keyed_container(key):
                st.markdown(theme.choice_tile(title, desc, icon), unsafe_allow_html=True)
                if st.button(title, key=f"{key}_btn"):
                    on_pick(choice)
        st.markdown(
            f'<p style="margin: 4px 0 0; font-size: 13px; color: {theme.TEXT_MUTED}">'
            f"Most issues are fixed by a suggestion without waiting for an agent.</p>",
            unsafe_allow_html=True,
        )

def render_again_chips(on_pick):
    with keyed_container("chat_actions_again"):
        a, b, _ = st.columns([1.2, 1.1, 2])
        if a.button("Check ticket status", key="again_status"):
            on_pick("Check Ticket Status")
        if b.button("Submit an issue", key="again_submit"):
            on_pick("Submit an Issue")

####################### INPUT #######################

def should_disable_chat_input():
    return (
        (st.session_state.step in [0, 4] and st.session_state.buttons_shown)
        or (st.session_state.step == 3 and st.session_state.resolution_buttons_shown)
        or st.session_state.step == 6
    )

def get_chat_placeholder():
    step = st.session_state.step
    if step == 10:
        return "Type your feedback here..."
    if step == 0:
        return "Pick an option above to begin"
    if step == 3:
        return "Answer the question above to continue"
    if step == 6:
        return "Choose the options above to continue"
    if step == 5:
        return "Your work email"
    return "Type your message..."
