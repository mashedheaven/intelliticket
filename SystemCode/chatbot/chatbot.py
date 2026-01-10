import streamlit as st
import requests
import time

####################### INIT #######################

API_URL = "http://localhost:8000"

defaults = {
    "messages": [],
    "step": 0,
    "name": "",
    "email": "",
    "issue": "",
    "urgency": "",
    "impact": "",
    "extra_info": {},
    "clarification_questions": [],
    "clarification_answers": {},
    "current_question_index": 0,
    "processed": False,
    "asked_urgency": False,
    "asked_impact": False,
    "feedback_given": False,
    "feedback_response": None,
    "asked_feedback": False
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

st.markdown("""
    <div style="background-color:#e6f2ff; padding: 10px; border-radius: 5px; margin-bottom: 20px;">
        <h2 style="color: black; margin: 0;">Intelligent Ticketing Management System</h2>
    </div>
""", unsafe_allow_html=True)

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

def bot_say(message, delay=0.05):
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

def handle_input(user_input):
    if user_input.lower() in ["restart", "reset", "start over"]:
        for k, v in defaults.items():
            st.session_state[k] = v
        st.rerun()
        return

    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    step = st.session_state.step

    if step == 0:
        st.session_state.name = user_input
        st.session_state.step = 1
        bot_say("Thanks! What's your email?")

    elif step == 1:
        st.session_state.email = user_input
        st.session_state.step = 2
        bot_say("Got it. Please describe your issue.")

    elif step == 2:
        st.session_state.issue = user_input
        res = requests.post(f"{API_URL}/missinginfo", json={
            "name": st.session_state.name,
            "email": st.session_state.email,
            "issue": st.session_state.issue,
            "extra_info": {}
        }).json()

        if res["missing"]:
            st.session_state.clarification_questions = res["clarifications"]
            st.session_state.step = 2.5
            st.session_state.current_question_index = 0
            bot_say(f"{res['title']}:\n\n{res['clarifications'][0]}")
        else:
            st.session_state.step = 3
            st.rerun()

    elif step == 2.5:
        idx = st.session_state.current_question_index
        question = st.session_state.clarification_questions[idx]
        st.session_state.clarification_answers[question] = user_input

        idx += 1
        if idx < len(st.session_state.clarification_questions):
            st.session_state.current_question_index = idx
            next_q = st.session_state.clarification_questions[idx]
            bot_say(next_q)
        else:
            st.session_state.step = 3
            st.rerun()

    elif step == 6:
        bot_say("🎉 Your issue has been resolved. Type `restart` if you'd like to raise another one!")

####################### URGENCY SELECTION (Step 3) #######################

if st.session_state.step == 3 and not st.session_state.urgency:
    if not st.session_state.asked_urgency:
        bot_say("How urgent is this issue?")
        st.session_state.asked_urgency = True

    col1, col2, col3, col4 = st.columns(4)
    urgency_buttons = ["Low", "Moderate", "High", "Critical"]
    for i, label in enumerate(urgency_buttons):
        with eval(f"col{i+1}"):
            if st.button(label, key=f"urgency_{label.lower()}"):
                st.session_state.urgency = label
                handle_input(label)
                st.session_state.step = 4
                st.rerun()

####################### IMPACT SELECTION (Step 4) #######################

if st.session_state.step == 4 and not st.session_state.impact:
    if not st.session_state.asked_impact:
        bot_say("Rate the impact of this issue:")
        st.session_state.asked_impact = True

    col1, col2, col3 = st.columns(3)
    impact_buttons = ["Low", "Medium", "High"]
    for i, label in enumerate(impact_buttons):
        with eval(f"col{i+1}"):
            if st.button(label, key=f"impact_{label.lower()}"):
                st.session_state.impact = label
                handle_input(label)
                st.session_state.step = 5
                st.rerun()

####################### PROCESS LOGIC (Step 5) #######################

if st.session_state.step == 5 and not st.session_state["processed"]:
    bot_say("Thanks! Let me process your issue...")

    with st.spinner("Processing your issue..."):
        data = {
            "name": st.session_state.name,
            "email": st.session_state.email,
            "issue": st.session_state.issue,
            "extra_info": {
                "clarification_answers": st.session_state.clarification_answers
            }
        }

        category = requests.post(f"{API_URL}/category", json=data).json()["category"]
        impact = requests.post(f"{API_URL}/impact", json={"impact": st.session_state.impact}).json()["impact"]
        support_group = requests.post(f"{API_URL}/supportgrp", json=data).json()["support_group"]
        priority = requests.post(f"{API_URL}/priority", json={
            "urgency": st.session_state.urgency,
            "impact": impact
        }).json()["priority"]
        agent_level = requests.post(f"{API_URL}/agentlevel", json={"priority": priority}).json()["agent_level"]
        agent = requests.post(f"{API_URL}/agent", json={
            "support_group": support_group,
            "agent_level": agent_level
        }).json()["agent"]
        resolution = requests.post(f"{API_URL}/resolution", json=data).json()["resolution"]

        st.session_state.step = 6
        st.session_state["processed"] = True

        bot_say(f"📩 {resolution}\n\n")
        time.sleep(2)
        bot_say(
            f"✅ Here's the summary:\n\n"
            f"- **Category**: {category}\n"
            f"- **Urgency**: {st.session_state.urgency}\n"
            f"- **Impact**: {impact}\n"
            f"- **Priority**: {priority}\n"
            f"- **Support Group**: {support_group}\n"
            f"- **Agent Assigned**: {agent}\n\n"
            f"🔁 If you'd like to raise another issue, just type `restart`."
        )
        st.session_state.step = 6.5

####################### FEEDBACK STEP (Step 6.5) #######################

if st.session_state.step == 6.5 and not st.session_state.feedback_given:
    if not st.session_state.asked_feedback:
        bot_say("### Did this solve your issue?")
        st.session_state.asked_feedback = True

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("👍", key="feedback_up"):
            st.session_state.feedback_response = "positive"
            st.session_state.feedback_given = True
            st.session_state.step = 7
            st.rerun()

    with col2:
        if st.button("👎", key="feedback_down"):
            st.session_state.feedback_response = "negative"
            st.session_state.feedback_given = True
            st.session_state.step = 7
            st.rerun()

####################### FEEDBACK RESPONSE (Step 7) #######################

if st.session_state.step == 7 and st.session_state.feedback_response:
    if st.session_state.feedback_response == "positive":
        bot_say("We are glad that your issue has been resolved. Have a nice day!")
    elif st.session_state.feedback_response == "negative":
        bot_say("We apologise that we are not able to resolve your issue immediately. Our agent will look through your issue.")
    st.session_state.step = 8  # Prevent re-triggering

####################### FIRST PROMPT #######################

if len(st.session_state.messages) == 0:
    bot_say("Hi there! Please enter your name")

user_input = st.chat_input("Type your message...")
if user_input:
    handle_input(user_input)
