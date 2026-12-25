import streamlit as st

st.set_page_config(page_title="IntelliTicket", page_icon="🎫", layout="wide")

from incident_dashboard import render_dashboard
from ui_components import (
    init_session, inject_chatbot_css, render_sidebar, render_header, display_chat_history,
    should_disable_chat_input, get_chat_placeholder, user_say
)
from state_handlers import (
    handle_step_0, handle_step_1, handle_step_2, handle_step_3,
    handle_step_4, handle_step_5, handle_step_6, handle_step_9, handle_step_10
)
from theme import looks_like_ticket_id

####################### INIT #######################

init_session()

####################### LAYOUT #######################

option = render_sidebar()
inject_chatbot_css(option)

if option == "Dashboard":
    with st.spinner("Loading Dashboard..."):
        render_dashboard()

elif option == "Chatbot":
    render_header()
    display_chat_history()

    user_input = st.chat_input(get_chat_placeholder(), key="chat_box", disabled=should_disable_chat_input())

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
    elif st.session_state.step == 9:
        handle_step_9()

    # Input driven steps
    if user_input:
        asking_for_id = st.session_state.step == 2 and st.session_state.user_choice == "Check Ticket Status"
        user_say(user_input, mono=asking_for_id and looks_like_ticket_id(user_input))
        if st.session_state.step == 2:
            handle_step_2(user_input)
        elif st.session_state.step == 5:
            handle_step_5(user_input)
        elif st.session_state.step == 10:
            handle_step_10(user_input)
