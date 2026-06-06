import streamlit as st
from services import check_ticket_status, get_issue_resolution, create_resolved_ticket, assign_and_create_ticket, get_employee_name_by_email
from ui_components import bot_say, user_say

def handle_step_0():
    if not st.session_state.messages:
        bot_say("Hi there! Do you want to check your ticket status or submit an issue?")

    if st.session_state.buttons_shown:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Check Ticket Status"):
                st.session_state.user_choice = "Check Ticket Status"
                st.session_state.step = 1
                user_say("Check Ticket Status")
                st.session_state.buttons_shown = False
                st.rerun()
        with col2:
            if st.button("Submit an Issue"):
                st.session_state.user_choice = "Submit an Issue"
                st.session_state.step = 1
                user_say("Submit an Issue")
                st.session_state.buttons_shown = False
                st.rerun()

def handle_step_1():
    if st.session_state.user_choice == "Check Ticket Status":
        bot_say("Please enter your ticket ID.")
    elif st.session_state.user_choice == "Submit an Issue":
        bot_say("Please describe your issue in detail.")
    st.session_state.step = 2

def handle_step_2(user_input):
    if st.session_state.user_choice == "Check Ticket Status":
        success, data = check_ticket_status(user_input)
        if success:
            email = data.get("requester_email", "Unknown")
            assigned_to_email = data.get("assigned_to_email", "Unknown")
            ticket_status = data.get("state", "Unknown")
            category = data.get("classified_category", "Unknown")
            sub_category = data.get("classified_sub_category", "Unknown")
            bot_say(f"✅ Ticket Details:\n- **Email:** {email}\n- **Assigned To:**({assigned_to_email})\n- **Status:** {ticket_status}\n- **Category:** {category}\n- **SubCategory:** {sub_category}")
        else:
            bot_say(f"❌ Ticket ID `{user_input}` does not exist or there was an error.")
        st.session_state.step = 4

    elif st.session_state.user_choice == "Submit an Issue":
        success, data = get_issue_resolution(user_input)
        if success:
            st.session_state.category = data.get("category", "Unknown")
            st.session_state.subcategory = data.get("subCategory")
            st.session_state.resolutions = data.get("resolutions", [])
            st.session_state.issue_text = user_input
            st.session_state.resolution_index = 0
            st.session_state.resolution_feedback_given = False
            st.session_state.resolution_buttons_shown = True

            if st.session_state.resolutions:
                first = st.session_state.resolutions[0]
                bot_say(f"🔍 Issue classified as **{st.session_state.category} > {st.session_state.subcategory}**")
                bot_say(f"🔁 Here's a suggestion to resolve your issue:\n{first}")
                st.session_state.step = 3
            else:
                bot_say("❌ No resolutions found.")
                st.session_state.step = 4
        else:
            bot_say(f"❌ Failed to get resolution.")
            st.session_state.step = 4

def handle_step_3():
    if not st.session_state.resolution_feedback_given:
        if not any(m["content"] == "Did this solve your issue?" for m in st.session_state.messages[-3:]):
            bot_say("Did this solve your issue?")

        if st.session_state.resolution_buttons_shown:
            col1, col2 = st.columns(2)
            if col1.button("Yes"):
                user_say("Yes")
                st.session_state.resolution_feedback_given = True
                st.session_state.resolution_buttons_shown = False
                st.session_state.step = 4
                bot_say("🎉 That's great, have a good day!")
                
                success, ticket_id = create_resolved_ticket()
                if success:
                    bot_say(f"📝 Your issue has been resolved. Ticket `{ticket_id}` has been created for your reference.")
                else:
                    bot_say("❌ Failed to create ticket.")
                st.rerun()

            elif col2.button("No"):
                user_say("No")
                st.session_state.resolution_index += 1
                st.session_state.resolution_buttons_shown = False

                if st.session_state.resolution_index < len(st.session_state.resolutions):
                    next_res = st.session_state.resolutions[st.session_state.resolution_index]
                    bot_say(f"🔁 Here's another suggestion:\n{next_res}")
                    st.session_state.resolution_buttons_shown = True
                    st.session_state.step = 3
                else:
                    bot_say("😕 Sorry, we're out of suggestions.")
                    bot_say("📧 Please enter your email so a support agent can reach out to you.")
                    st.session_state.step = 5
                st.rerun()

def handle_step_4():
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Check Ticket Status"):
            st.session_state.user_choice = "Check Ticket Status"
            st.session_state.step = 1
            user_say("Check Ticket Status")
            st.session_state.buttons_shown = False
            st.rerun()
    with col2:
        if st.button("Submit an Issue"):
            st.session_state.user_choice = "Submit an Issue"
            st.session_state.step = 1
            user_say("Submit an Issue")
            st.session_state.buttons_shown = False
            st.rerun()

def handle_step_5(user_input):
    st.session_state.user_email = user_input
    name = get_employee_name_by_email(user_input)
    if name:
        bot_say(f"Hi, {name}!")
    bot_say("How urgent is this issue?")
    st.session_state.step = 6
    st.rerun()

def handle_step_6():
    urgency_clicked = False
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Immediate"):
            urgency_clicked = True
            st.session_state.urgency_level = "Immediate"
            user_say("Immediate")
    with col2:
        if st.button("Today"):
            urgency_clicked = True
            st.session_state.urgency_level = "Today"
            user_say("Today")
    with col3:
        if st.button("Within 3 days"):
            urgency_clicked = True
            st.session_state.urgency_level = "Within 3 days"
            user_say("Within 3 days")

    if urgency_clicked:
        bot_say("How many people will this issue impact?")
        st.session_state.step = 7
        st.session_state.buttons_shown = True
        st.rerun()

def handle_step_7():
    if not any(m["content"] == "How many people will this issue impact?" for m in st.session_state.messages[-3:]):
        bot_say("How many people will this issue impact?")
    st.session_state.buttons_shown = True
    col1, col2, col3, col4 = st.columns(4)
    
    def handle_impact_selection(impact):
        st.session_state.people_impacted = impact
        user_say(impact)
        st.session_state.buttons_shown = False
        st.session_state.step = 8
        st.rerun()

    if col1.button("Global"): handle_impact_selection("Global")
    if col2.button("Several Users"): handle_impact_selection("Several Users")
    if col3.button("Department"): handle_impact_selection("Department")
    if col4.button("One User"): handle_impact_selection("One User")

def handle_step_8():
    if not any(m["content"] == "How severe is your issue?" for m in st.session_state.messages[-3:]):
        bot_say("How severe is your issue?")
    st.session_state.buttons_shown = True

    col1, col2, col3 = st.columns(3)
    def handle_severity_selection(severity):
        st.session_state.severity = severity
        user_say(severity)
        st.session_state.buttons_shown = False
        st.session_state.step = 9
        st.rerun()

    if col1.button("Low"): handle_severity_selection("Low")
    if col2.button("Medium"): handle_severity_selection("Medium")
    if col3.button("High"): handle_severity_selection("High")

def handle_step_9():
    ticket_payload = {
        "text": st.session_state.issue_text,
        "label": st.session_state.category,
        "sublabel": st.session_state.subcategory,
        "user_email": st.session_state.user_email,
        "impact": st.session_state.people_impacted,
        "urgency": st.session_state.urgency_level,
        "severity": st.session_state.severity,
        "state": "Pending"
    }
    success, data = assign_and_create_ticket(ticket_payload)

    if success:
        assigned_agent = data.get("assigned_to_name", "Unknown Agent")
        ticket_id = data.get("number", "Unknown Ticket ID")
        assigned_to_email = data.get("assigned_to_email", "Unknown Email")
        bot_say(f"✅ Your ticket has been created and assigned to **{assigned_agent}**.\nYour ticket ID is **{ticket_id}**.\nYou can check your ticket status using your ticket ID. You can reach out to {assigned_to_email}.")
        bot_say("Please provide your feedback on the resolutions provided by the chatbot.")
        st.session_state.step = 10
    else:
        bot_say("❌ Failed to assign agent and create ticket. Please try again later.")
        st.session_state.step = 4
    st.rerun()

def handle_step_10(user_input):
    bot_say("Thank you for your feedback")
    st.session_state.step = 4
    st.rerun()
