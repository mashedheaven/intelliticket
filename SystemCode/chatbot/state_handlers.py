import streamlit as st
from services import check_ticket_status, get_issue_resolution, create_resolved_ticket, assign_and_create_ticket, get_employee_name_by_email
from ui_components import bot_say, user_say, keyed_container, render_choice_tiles, render_again_chips
from theme import first_name, TEXT, TEXT_DIM, TEXT_STRONG, HEADING_FONT

URGENCY_OPTIONS = ["Immediate", "Today", "Within 3 days"]
IMPACT_OPTIONS = ["Global", "Several Users", "Department", "One User"]
SEVERITY_OPTIONS = ["Low", "Medium", "High"]

####################### SHARED #######################

def start_flow(choice):
    st.session_state.user_choice = choice
    st.session_state.screen = "status" if choice == "Check Ticket Status" else "submit"
    st.session_state.step = 1
    user_say(choice[0] + choice[1:].lower())
    st.session_state.buttons_shown = False
    st.rerun()

def show_suggestion(intro, show_class=False):
    i = st.session_state.resolution_index
    bot_say(intro, card={"type": "suggestion", "data": {
        "resolution": st.session_state.resolutions[i],
        "position": i + 1,
        "total": len(st.session_state.resolutions),
        "category": st.session_state.category,
        "subcategory": st.session_state.subcategory,
        "show_class": show_class,
    }})

####################### STEPS #######################

def handle_step_0():
    if not st.session_state.messages:
        bot_say("Hi there! Do you want to check your ticket status or submit an issue?")

    if st.session_state.buttons_shown:
        render_choice_tiles(start_flow)

def handle_step_1():
    if st.session_state.user_choice == "Check Ticket Status":
        bot_say("Please enter your ticket ID.")
    elif st.session_state.user_choice == "Submit an Issue":
        bot_say("Please describe your issue in detail.")
    st.session_state.step = 2

def handle_step_2(user_input):
    if st.session_state.user_choice == "Check Ticket Status":
        success, data = check_ticket_status(user_input.strip())
        if success:
            bot_say("Here's the latest on your ticket.", card={"type": "status", "data": data})
        else:
            bot_say(f"Ticket ID `{user_input}` does not exist or there was an error.")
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
                show_suggestion("", show_class=True)
                st.session_state.step = 3
            else:
                bot_say("No resolutions found.")
                st.session_state.step = 4
        else:
            bot_say("Failed to get resolution.")
            st.session_state.step = 4

    # Draw the next step's buttons straight away instead of waiting for another interaction.
    st.rerun()

def handle_step_3():
    if st.session_state.resolution_feedback_given or not st.session_state.resolution_buttons_shown:
        return

    is_last = st.session_state.resolution_index >= len(st.session_state.resolutions) - 1
    with keyed_container("chat_actions_fix"):
        st.markdown(f'<span style="font-size: 15px; color: {TEXT}">Did this solve your issue?</span>', unsafe_allow_html=True)
        yes_col, no_col, _ = st.columns([1, 1.25, 1.4])
        yes = yes_col.button("✓ Yes, it's fixed", key="fix_yes", type="primary")
        no = no_col.button("No, contact an agent" if is_last else "No, show another fix", key="fix_no")

    if yes:
        user_say("Yes")
        st.session_state.resolution_feedback_given = True
        st.session_state.resolution_buttons_shown = False
        st.session_state.step = 4
        st.session_state.screen = "resolved"

        success, ticket_id = create_resolved_ticket()
        if success:
            bot_say("That's great, have a good day!", card={"type": "resolved", "data": {
                "number": ticket_id,
                "category": st.session_state.category,
                "subcategory": st.session_state.subcategory,
                "suggestion_no": st.session_state.resolution_index + 1,
            }})
        else:
            bot_say("That's great, have a good day!")
            bot_say("Failed to create ticket.")
        st.rerun()

    elif no:
        user_say("No")
        st.session_state.resolution_index += 1

        if st.session_state.resolution_index < len(st.session_state.resolutions):
            show_suggestion("Here's another suggestion.")
            st.session_state.step = 3
        else:
            st.session_state.resolution_buttons_shown = False
            st.session_state.screen = "contact"
            bot_say("Sorry, we're out of suggestions.")
            bot_say("Please enter your email so a support agent can reach out to you.")
            st.session_state.step = 5
        st.rerun()

def handle_step_4():
    render_again_chips(start_flow)

def handle_step_5(user_input):
    st.session_state.user_email = user_input.strip()
    name = get_employee_name_by_email(st.session_state.user_email)
    bot_say(f"Hi, {first_name(name)}!" if name else "Thanks, an agent will reach you at that address.")
    st.session_state.urgency_level = ""
    st.session_state.people_impacted = None
    st.session_state.severity = ""
    st.session_state.step = 6
    st.rerun()

def _option_row(label, options, state_key):
    st.markdown(f'<span style="font-size: 13px; font-weight: 500; color: {TEXT_DIM}">{label}</span>', unsafe_allow_html=True)
    cols = st.columns(len(options))
    for col, option in zip(cols, options):
        picked = st.session_state[state_key] == option
        if col.button(option, key=f"{state_key}_{option}", type="primary" if picked else "secondary"):
            st.session_state[state_key] = option
            st.rerun()

def handle_step_6():
    """Urgency, impact and severity in one card, then create the ticket."""
    with keyed_container("triage_card"):
        st.markdown(
            f'<div style="display: flex; flex-direction: column; gap: 4px; padding: 10px 2px 6px">'
            f'<span style="{HEADING_FONT}; font-size: 18px; font-weight: 600; color: {TEXT_STRONG}">Help us prioritise it</span>'
            f'<span style="font-size: 13px; color: {TEXT_DIM}">Three quick taps and it goes to the right agent.</span></div>',
            unsafe_allow_html=True,
        )
        _option_row("How urgent is this issue?", URGENCY_OPTIONS, "urgency_level")
        _option_row("How many people will this issue impact?", IMPACT_OPTIONS, "people_impacted")
        _option_row("How severe is your issue?", SEVERITY_OPTIONS, "severity")

        picks = [st.session_state.urgency_level, st.session_state.people_impacted, st.session_state.severity]
        ready = all(picks)
        summary = f"{picks[0]} · {picks[1]} · {picks[2]} severity" if ready else "Pick one option in each row."
        note, action = st.columns([2, 1])
        note.markdown(f'<span style="font-size: 13px; color: {TEXT_DIM}">{summary}</span>', unsafe_allow_html=True)
        if action.button("Create ticket →", key="create_ticket", type="primary", disabled=not ready):
            user_say(" · ".join(picks))
            st.session_state.step = 9
            st.rerun()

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
        st.session_state.screen = "created"
        bot_say(f"Your ticket has been created and assigned to **{assigned_agent}**.", card={"type": "assigned", "data": {
            "ticket": data,
            "category": st.session_state.category,
            "subcategory": st.session_state.subcategory,
            "urgency": st.session_state.urgency_level,
            "impact": st.session_state.people_impacted,
            "severity": st.session_state.severity,
        }})
        bot_say("Please provide your feedback on the resolutions provided by the chatbot.")
        st.session_state.step = 10
    else:
        bot_say("Failed to assign agent and create ticket. Please try again later.")
        st.session_state.step = 4
    st.rerun()

def handle_step_10(user_input):
    bot_say("Thank you for your feedback")
    st.session_state.step = 4
    st.rerun()
