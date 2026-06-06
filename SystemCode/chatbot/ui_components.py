import streamlit as st
import time

def inject_chatbot_css():
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
            
            html, body, [class*="css"] {
                font-family: 'Inter', sans-serif;
            }
            
            [data-testid="stSidebar"] {
                background-color: #1E293B; 
                color: #F8FAFC;
            }
            
            [data-testid="stSidebar"] * {
                color: #F8FAFC !important;
            }

            /* Message bubbles */
            [data-testid="stChatMessage"] {
                background-color: #ffffff;
                border-radius: 12px;
                padding: 10px;
                box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06);
                margin-bottom: 12px;
            }
            
            /* User message styling */
            [data-testid="stChatMessage"][data-baseweb="block"]:nth-child(even) {
                background-color: #E0F2FE;
            }
            
            .stButton>button {
                border-radius: 8px;
                font-weight: 500;
                transition: all 0.2s ease;
            }
            
            .stButton>button:hover {
                transform: translateY(-1px);
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
            }
        </style>
        """,
        unsafe_allow_html=True
    )

def render_header():
    st.markdown("""
        <div style="background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%); padding: 15px; border-radius: 10px; margin-bottom: 25px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
            <h2 style="color: white; margin: 0; font-weight: 600;">🤖 Intelligent Ticketing Management System</h2>
        </div>
    """, unsafe_allow_html=True)

def bot_say(message, delay=0.03):
    container = st.chat_message("assistant")
    full_msg = ""
    with container:
        msg_placeholder = st.empty()
        for chunk in message.split():
            full_msg += chunk + " "
            msg_placeholder.markdown(full_msg + "▌")
            time.sleep(delay)
        msg_placeholder.markdown(full_msg)
    st.session_state.messages.append({"role": "assistant", "content": full_msg.strip()})

def user_say(message):
    with st.chat_message("user"):
        st.markdown(message)
    st.session_state.messages.append({"role": "user", "content": message})

def display_chat_history():
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

def should_disable_chat_input():
    return (
        (st.session_state.step in [0, 4] and st.session_state.buttons_shown)
        or (st.session_state.step == 3 and st.session_state.resolution_buttons_shown)
        or (st.session_state.step == 6 and not st.session_state.urgency_level)
        or (st.session_state.step == 7 and st.session_state.buttons_shown)
    )

def get_chat_placeholder():
    if st.session_state.step == 10:
        return "Type your feedback here..."
    return "Type your message..."
