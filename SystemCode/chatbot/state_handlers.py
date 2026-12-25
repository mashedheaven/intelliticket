from concurrent.futures import ThreadPoolExecutor
import streamlit as st
from services import check_ticket_status, get_issue_resolution, create_resolved_ticket, assign_and_create_ticket, get_employee_name_by_email, save_feedback
from ui_components import bot_say, user_say, render_choice_tiles, render_again_chips
from theme import first_name, label_or_none, looks_like_email, TEXT, TEXT_DIM, TEXT_STRONG, HEADING_FONT

URGENCY_OPTIONS = ["Immediate", "Today", "Within 3 days", "Within a week"]
IMPACT_OPTIONS = ["Global", "Several Users", "Department", "One User"]
SEVERITY_OPTIONS = ["Low", "Medium", "High"]

SERVICE_DOWN = "The ticketing service isn't answering right now. Please try again in a minute."

# Each step saves its state before the bot starts typing: clicking anything mid-sentence
# reruns the app, and a half-saved step would repeat itself.
#
# Buttons that people tap quickly or double click are drawn in a fragment. There, the next click waits
# for the one before it. Elsewhere it cuts that one off, even if its button has not been handled yet.

ticket_requests = ThreadPoolExecutor()

####################### SHARED #######################

def start_flow(choice):
    st.session_state.user_choice = choice
    st.session_state.screen = "status" if choice == "Check Ticket Status" else "submit"
    st.session_state.step = 1
    st.session_state.buttons_shown = False
    user_say(choice[0] + choice[1:].lower())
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
    st.session_state.step = 2
    if st.session_state.user_choice == "Check Ticket Status":
        bot_say("Please enter your ticket ID.")
    elif st.session_state.user_choice == "Submit an Issue":
        bot_say("Please describe your issue in detail.")

def handle_step_2(user_input):
    if st.session_state.user_choice == "Check Ticket Status":
        ticket_id = user_input.strip().upper()
        with st.spinner("Looking up your ticket..."):
            success, data = check_ticket_status(ticket_id)
        if success:
            st.session_state.step = 4
            bot_say("Here's the latest on your ticket.", card={"type": "status", "data": data})
        elif data == 404:
            # Stay on this step, so the ID can simply be typed again.
            bot_say(f"I can't find a ticket with the ID `{ticket_id}`. Please check it and enter it again.")
        else:
            st.session_state.step = 4
            bot_say(SERVICE_DOWN)

    elif st.session_state.user_choice == "Submit an Issue":
        with st.spinner("Looking for fixes..."):
            success, data = get_issue_resolution(user_input)
        if success:
            st.session_state.category = data.get("category", "Unknown")
            st.session_state.subcategory = data.get("subCategory")
            # "No matching resolution found." comes back as if it were a fix. It isn't one.
            st.session_state.resolutions = [r for r in data.get("resolutions", []) if label_or_none(r)]
            st.session_state.issue_text = user_input
            st.session_state.resolution_index = 0
            st.session_state.resolution_feedback_given = False
            st.session_state.resolution_buttons_shown = True
            st.session_state.urgency_level = ""
            st.session_state.people_impacted = None
            st.session_state.severity = ""

            if st.session_state.resolutions:
                st.session_state.step = 3
                show_suggestion("", show_class=True)
            else:
                st.session_state.step = 5
                st.session_state.screen = "contact"
                bot_say("I don't have a suggested fix for this one, so let's get a support agent on it.", card={
                    "type": "classified", "data": {"category": st.session_state.category, "subcategory": st.session_state.subcategory},
                }, then="Please enter your email so they can reach out to you.")
        else:
            st.session_state.step = 4
            bot_say(SERVICE_DOWN)

    # Draw the next step's buttons straight away instead of waiting for another interaction.
    st.rerun()

@st.fragment
def handle_step_3():
    if st.session_state.resolution_feedback_given or not st.session_state.resolution_buttons_shown:
        return

    is_last = st.session_state.resolution_index >= len(st.session_state.resolutions) - 1
    with st.container(key="chat_actions_fix"):
        st.markdown(f'<span style="font-size: 15px; color: {TEXT}">Did this solve your issue?</span>', unsafe_allow_html=True)
        with st.container(horizontal=True):
            yes = st.button("✓ Yes, it's fixed", key="fix_yes", type="primary")
            no = st.button("No, contact an agent" if is_last else "No, show another fix", key="fix_no")

    if yes:
        st.session_state.resolution_feedback_given = True
        st.session_state.resolution_buttons_shown = False
        st.session_state.step = 4
        st.session_state.screen = "resolved"
        user_say("Yes")

        success, ticket_id = create_resolved_ticket(
            st.session_state.issue_text,
            label_or_none(st.session_state.category),
            label_or_none(st.session_state.subcategory),
            st.session_state.resolutions[st.session_state.resolution_index],
        )
        if success:
            bot_say("That's great, have a good day!", card={"type": "resolved", "data": {
                "number": ticket_id,
                "category": st.session_state.category,
                "subcategory": st.session_state.subcategory,
                "suggestion_no": st.session_state.resolution_index + 1,
            }})
        else:
            bot_say("That's great, have a good day! I couldn't log it as a ticket just now, but there's nothing else you need to do.")
        st.rerun()

    elif no:
        st.session_state.resolution_index += 1
        user_say("No")

        if st.session_state.resolution_index < len(st.session_state.resolutions):
            show_suggestion("Here's another suggestion.")
        else:
            st.session_state.resolution_buttons_shown = False
            st.session_state.screen = "contact"
            st.session_state.step = 5
            bot_say("Sorry, we're out of suggestions.",
                    then="Please enter your email so a support agent can reach out to you.")
        st.rerun()

def handle_step_4():
    render_again_chips(start_flow)

def handle_step_5(user_input):
    email = user_input.strip()
    if not looks_like_email(email):
        bot_say("That doesn't look like an email address. Please check it and enter it again.")
        st.rerun()

    st.session_state.user_email = email
    st.session_state.step = 6
    name = get_employee_name_by_email(email)
    bot_say(f"Hi, {first_name(name)}!" if name else "Thanks, an agent will reach you at that address.")
    st.rerun()

def pick_option(state_key, option):
    if st.session_state.step == 6 and not st.session_state.ticket_request:
        st.session_state[state_key] = option

def send_ticket():
    step, ticket_request, messages = st.session_state.step, st.session_state.ticket_request, st.session_state.messages
    picks = (st.session_state.urgency_level, st.session_state.people_impacted, st.session_state.severity)
    payload = {
        "text": st.session_state.issue_text,
        "label": label_or_none(st.session_state.category),
        "sublabel": label_or_none(st.session_state.subcategory),
        "user_email": st.session_state.user_email,
        "impact": st.session_state.people_impacted,
        "urgency": st.session_state.urgency_level,
        "severity": st.session_state.severity,
        "state": "Pending"
    }
    # Any use of st.session_state can stop the run, if the user has clicked something else in the meantime.
    # There is none from here on, so the ticket is either sent and remembered, or not sent at all.
    # The second half of a double click comes while the ticket is being created, or after that.
    if step == 6 and not ticket_request:
        messages.append({"role": "user", "content": " · ".join(picks), "mono": False})
        ticket_request["sent"] = ticket_requests.submit(assign_and_create_ticket, payload)

def _option_row(label, options, state_key):
    with st.container(key=f"triage_{state_key}"):
        st.markdown(f'<span style="font-size: 13px; font-weight: 500; color: {TEXT_DIM}">{label}</span>', unsafe_allow_html=True)
        with st.container(horizontal=True):
            for option in options:
                picked = st.session_state[state_key] == option
                st.button(option, key=f"{state_key}_{option}", type="primary" if picked else "secondary",
                          on_click=pick_option, args=(state_key, option))

@st.fragment
def handle_step_6():
    """Urgency, impact and severity in one card, then create the ticket."""
    if st.session_state.ticket_request:  # just sent
        st.session_state.step = 9
        st.rerun()
    with st.container(key="triage_card"):
        st.markdown(
            f'<div style="display: flex; flex-direction: column; gap: 4px">'
            f'<span style="{HEADING_FONT}; font-size: 18px; font-weight: 600; color: {TEXT_STRONG}">Help us prioritise it</span>'
            f'<span style="font-size: 13px; color: {TEXT_DIM}">Three quick taps and it goes to the right team.</span></div>',
            unsafe_allow_html=True,
        )
        _option_row("How urgent is this issue?", URGENCY_OPTIONS, "urgency_level")
        _option_row("How many people will this issue impact?", IMPACT_OPTIONS, "people_impacted")
        _option_row("How severe is your issue?", SEVERITY_OPTIONS, "severity")

        picks = [st.session_state.urgency_level, st.session_state.people_impacted, st.session_state.severity]
        ready = all(picks)
        summary = f"{picks[0]} · {picks[1]} · {picks[2]} severity" if ready else "Pick one option in each row."
        with st.container(horizontal=True, vertical_alignment="center", key="triage_submit"):
            st.markdown(f'<span style="font-size: 13px; color: {TEXT_DIM}">{summary}</span>', unsafe_allow_html=True)
            st.button("Create ticket →", key="create_ticket", type="primary", disabled=not ready, on_click=send_ticket)

def handle_step_9():
    # If the user clicks away while the ticket is being created, coming back waits for the same request.
    ticket_request = st.session_state.ticket_request
    with st.spinner("Creating your ticket..."):
        success, data = ticket_request["sent"].result()
    # 422: the email is the only free-text field the API validates, and it is stricter than we are.
    st.session_state.step = 10 if success else 5 if data == 422 else 6
    ticket_request.clear()

    if success:
        st.session_state.screen = "created"
        st.session_state.ticket_number = data.get("number")
        # No name comes back when the ticket went to the shared support mailbox.
        assigned_agent = data.get("assigned_to_name")
        intro = f"assigned to **{assigned_agent}**" if assigned_agent else "sent to the support team"
        bot_say(f"Your ticket has been created and {intro}.", card={"type": "assigned", "data": {
            "ticket": data,
            "category": st.session_state.category,
            "subcategory": st.session_state.subcategory,
            "urgency": st.session_state.urgency_level,
            "impact": st.session_state.people_impacted,
            "severity": st.session_state.severity,
        }}, then="Please provide your feedback on the chatbot.")
    elif data == 422:
        bot_say(f"The ticketing service didn't accept `{st.session_state.user_email}`. Please enter another email address.")
    else:
        bot_say("I couldn't create your ticket just now. Your answers are saved below, so you can try again.")
    st.rerun()

def handle_step_10(user_input):
    st.session_state.step = 4
    with st.spinner("Saving your feedback..."):
        saved = save_feedback(st.session_state.ticket_number, st.session_state.user_email, user_input)
    bot_say("Thank you for your feedback" if saved else "Thank you. I couldn't save your feedback just now, but your ticket is safe.")
    st.rerun()
