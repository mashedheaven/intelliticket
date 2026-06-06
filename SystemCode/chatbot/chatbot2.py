import streamlit as st
from incident_dashboard import render_dashboard
from ui_components import (
    inject_chatbot_css, render_header, display_chat_history, 
    should_disable_chat_input, get_chat_placeholder, user_say
)
from state_handlers import (
    handle_step_0, handle_step_1, handle_step_2, handle_step_3, 
    handle_step_4, handle_step_5, handle_step_6, handle_step_7, 
    handle_step_8, handle_step_9, handle_step_10
)

####################### INIT #######################

defaults = {
    "messages": [],
    "step": 0,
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
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

####################### STYLING #######################

inject_chatbot_css()

####################### LAYOUT #######################

option = st.sidebar.selectbox(
    "View:",
    ("Chatbot", "Dashboard"),
)
    
if option == "Dashboard":
    with st.spinner("Loading Dashboard..."):
        render_dashboard()

elif option == "Chatbot":
    render_header()
    display_chat_history()
    
    user_input = st.chat_input(get_chat_placeholder(), disabled=should_disable_chat_input())

    ####################### ROUTER #######################

    # Non-input driven steps
    if st.session_state.step == 0:
        handle_step_0()
    elif st.session_state.step == 1:
        handle_step_1()
    elif st.session_state.step == 3:
        handle_step_3()
    elif st.session_state.step == 4:
        handle_step_4()
    elif st.session_state.step == 6:
        handle_step_6()
    elif st.session_state.step == 7:
        handle_step_7()
    elif st.session_state.step == 8:
        handle_step_8()
    elif st.session_state.step == 9:
        handle_step_9()

    # Input driven steps
    if user_input:
        user_say(user_input)
        if st.session_state.step == 2:
            handle_step_2(user_input)
        elif st.session_state.step == 5:
            handle_step_5(user_input)
        elif st.session_state.step == 10:
            handle_step_10(user_input)
