import streamlit as st
import time
import requests
import uuid
import pandas as pd
import plotly.express as px
import numpy as np

API_URL = "http://127.0.0.1:8000"

####################### SIDEBAR MOCK DASHBOARD #######################

def display_dashboard():
    
    #%%
    # ----------------------------------------
    # Incident Analysis Dashboard (Streamlit)
    # ----------------------------------------

    import streamlit as st
    import pandas as pd
    import plotly.express as px


    # Streamlit app title
    st.title("Incident Analysis Dashboard")
    #%%
    # ----------------------------------------
    # 1. Load Data
    # ----------------------------------------
    topic_df = pd.read_csv('incident_topics.csv')
    temporal_df = pd.read_csv('temporal_clusters.csv')
    burnout_df = pd.read_csv('agent_burnout_predictions.csv')
    resolution_df = pd.read_csv('resolution_time_with_priority.csv')
    sentiment_df = pd.read_csv('customer_feedback_sentiment.csv')
    emotion_df = pd.read_csv('customer_feedback_sentiment.csv')
    #%%

    # ----------------------------------------
    # 2. Incident Topic Analysis (Top 10 Topics)
    # ----------------------------------------

    # Limit to top 10 incidents
    top_10_topics = topic_df.sort_values(by='Incident Count', ascending=False).head(10)

    fig_topic = px.bar(top_10_topics,
                    x='Topic Description',
                    y='Incident Count',
                    hover_data=['Percentage'],
                    labels={'Incident Count':'Number of Incidents'},
                    title='Top 10 Incident Counts by Topic')

    st.plotly_chart(fig_topic)
    #%%

    # ----------------------------------------
    # 3. Temporal Patterns of Incidents (Resized)
    # ----------------------------------------
    st.header("Temporal Patterns of Incidents")

    fig_temporal = px.scatter_3d(
        temporal_df,
        x='Hour', y='Weekday', z='Month',
        color='Temporal Cluster Label',
        title='Temporal Clustering of Incidents'
    )

    # Update figure dimensions (width and height)
    fig_temporal.update_layout(width=900, height=700)

    st.plotly_chart(fig_temporal)
    #%%

    # ----------------------------------------
    # 4. Agent Burnout Risk
    # ----------------------------------------
    st.header("Agent Burnout Risk Analysis")
    fig_burnout = px.bar(burnout_df,
                        x='Agent', y='Ticket Count', color='Burnout Risk',
                        labels={'Ticket Count':'Number of Tickets'},
                        title='Agent Workload and Burnout Risk')
    st.plotly_chart(fig_burnout)
    #%%

    # ----------------------------------------
    # 5. Resolution Time Predictions
    # Enhanced Resolution Time Prediction with SLA Analysis
    # ----------------------------------------
    st.header("Resolution Time Prediction by Priority and SLA")

    import plotly.express as px
    import pandas as pd

    # Load enhanced data with Priority and SLA
    resolution_df = pd.read_csv('resolution_time_with_priority.csv')

    # Add a column indicating SLA Breach clearly
    resolution_df['SLA Breach'] = resolution_df['Predicted Resolution Time (Hours)'] > resolution_df['SLA Hours']

    fig_sla = px.scatter(resolution_df,
                        x='Actual Resolution Time (Hours)',
                        y='Predicted Resolution Time (Hours)',
                        color='Priority',
                        symbol='SLA Breach',
                        labels={
                            'Actual Resolution Time (Hours)': 'Actual Resolution Time (Hours)',
                            'Predicted Resolution Time (Hours)': 'Predicted Resolution Time (Hours)',
                            'SLA Breach': 'SLA Breach'
                        },
                        title='Predicted vs Actual Resolution Times by Priority and SLA Breach')

    # Add SLA threshold lines for visual clarity
    for sla_hour in resolution_df['SLA Hours'].unique():
        fig_sla.add_shape(
            type="line",
            x0=0, y0=sla_hour, x1=max(resolution_df['Actual Resolution Time (Hours)']),
            y1=sla_hour,
            line=dict(dash='dash', width=1),
            name=f'SLA {sla_hour} hrs'
        )

    fig_sla.update_layout(width=900, height=600)

    st.plotly_chart(fig_sla)


    # ----------------------------------------
    # Enhanced SLA vs Predicted vs Actual Resolution Times
    # ----------------------------------------
    import streamlit as st
    import plotly.graph_objects as go
    import pandas as pd

    st.header("SLA vs Predicted vs Actual Resolution Times")


    # Sort the dataframe by SLA Hours for clarity
    resolution_df.sort_values('SLA Hours', inplace=True)

    # Plot clearly using grouped bars for each type of resolution time
    fig = go.Figure()

    # Actual Resolution Time bars
    fig.add_trace(go.Bar(
        x=resolution_df.index,
        y=resolution_df['Actual Resolution Time (Hours)'],
        name='Actual Resolution Time (Hours)',
        marker_color='lightblue'
    ))

    # Predicted Resolution Time bars
    fig.add_trace(go.Bar(
        x=resolution_df.index,
        y=resolution_df['Predicted Resolution Time (Hours)'],
        name='Predicted Resolution Time (Hours)',
        marker_color='orange'
    ))

    # SLA line
    fig.add_trace(go.Scatter(
        x=resolution_df.index,
        y=resolution_df['SLA Hours'],
        mode='lines+markers',
        name='SLA Hours',
        line=dict(color='red', dash='dash'),
        marker=dict(size=7)
    ))

    # Customize layout clearly
    fig.update_layout(
        barmode='group',
        xaxis_title='Incident Index',
        yaxis_title='Resolution Time (Hours)',
        legend_title='Metrics',
        title='Comparison of SLA, Predicted, and Actual Resolution Times',
        width=950,
        height=600
    )

    # Display in Streamlit
    st.plotly_chart(fig)


    # ----------------------------------------
    # Sentiment/Emotion Analysis from Customer feedback
    # ----------------------------------------

    st.header("Customer Satisfaction Analysis Dashboard")

    # Load customer satisfaction results
    satisfaction_df = pd.read_csv('customer_feedback_sentiment.csv')

    # Define explicit rating order (5 → 1 stars)
    rating_order = ['5 stars', '4 stars', '3 stars', '2 stars', '1 star']



    # Compute rating distribution
    rating_counts = satisfaction_df['Satisfaction Rating'].value_counts().reindex(rating_order).reset_index()
    rating_counts.columns = ['Rating', 'Count']
    rating_counts['Percentage'] = (rating_counts['Count'] / rating_counts['Count'].sum()) * 100

    # Bar chart explicitly ordered from 5 stars to 1 star
    fig_rating = px.bar(
        rating_counts,
        x='Percentage',
        y='Rating',
        orientation='h',
        text='Percentage',
        color='Rating',
        labels={'Percentage': 'Percentage (%)', 'Rating': 'Customer Satisfaction Rating'},
        title="Overall Customer Satisfaction Distribution (5-star to 1-star)",
        width=800, height=500
    )

    # Update layout clearly
    fig_rating.update_layout(yaxis={'categoryorder':'array', 'categoryarray': rating_order})
    fig_rating.update_traces(texttemplate='%{text:.2f}%', textposition='inside')

    st.plotly_chart(fig_rating)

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

####################### TITLE #######################
st.markdown(
    """
    <style>
        [data-testid="stSidebar"] {
            background-color: #E7F2FF; 
        }
    </style>
    """,
    unsafe_allow_html=True
)
option = st.sidebar.selectbox(
        "View:",
        ("Chatbot", "Dashboard"),
    )
# light_mode = st.sidebar.toggle("Toggle Light/Dark Mode")
# if light_mode:
#     st.markdown(
#     """
#     <style>
#         /* Main app background and text color */
#         .stApp {
#             font-color: #FFFFFF
#             background-color: #FFFFFF;
#             color: #FFFFFF;
#         }

#         /* Ensure all text elements use white color */
#         html, body, [class*="css"]  {
#             color: #FFFFFF;
#         }

#         /* Sidebar background and text */
#         [data-testid="stSidebar"] {
#             background-color: #222A44;
#             color: #FFFFFF;
#         }

#         /* Make sure widgets and text in sidebar are styled */
#         [data-testid="stSidebar"] * {
#             color: #FFFFFF;
#         }
#     </style>
#     """,
#     unsafe_allow_html=True
# )
    
# Add a spinner when the option is 'Admin' to show until the page finishes rendering
if option == "Dashboard":
    with st.spinner("Loading Dashboard..."):
        display_dashboard()

elif option == "Chatbot":
    
    st.markdown("""
        <div style="background-color:#e6f2ff; padding: 0px; border-radius: 5px; margin-bottom: 20px;">
            <h2 style="color: black; margin: 0;">֎ Intelligent Ticketing Management System</h2>
        </div>
    """, unsafe_allow_html=True)

    ####################### HELPER FUNCTIONS #######################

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

    def user_say(message):
        with st.chat_message("user"):
            st.markdown(message)
        st.session_state.messages.append({"role": "user", "content": message})

    def get_employee_name_by_email(email):
        response = requests.get(f"{API_URL}/employees")
        if response.status_code == 200:
            employees = response.json()
            for employee in employees:
                if employee.get("email").lower() == email.lower():
                    return employee.get("name")
            return "Employee not found."
        else:
            return f"Failed to fetch data. Status code: {response.status_code}"

    ####################### DISPLAY CHAT HISTORY #######################

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    ####################### INPUT DISABLING LOGIC #######################

    # Centralized logic for disabling chat input when any buttons are shown
    def should_disable_chat_input():
        # Disable chat input when:
        # - generic choice buttons (step 0/4)
        # - resolution feedback buttons (step 3)
        # - urgency buttons (step 6 and not clicked)
        # - impact buttons (step 7 and still shown)
        return (
            (st.session_state.step in [0, 4] and st.session_state.buttons_shown)
            or (st.session_state.step == 3 and st.session_state.resolution_buttons_shown)
            or (st.session_state.step == 6 and not st.session_state.urgency_level)
            or (st.session_state.step == 7 and st.session_state.buttons_shown)
        )

    # Change the placeholder text based on the current step
    placeholder_text = "Type your message..."
    if st.session_state.step == 10:
        placeholder_text = "Type your feedback here..."

    # Use a single chat_input with dynamic placeholder
    user_input = st.chat_input(placeholder_text, disabled=should_disable_chat_input())

    ####################### MAIN LOGIC #######################

    # Step 0: Greeting and main options
    if st.session_state.step == 0:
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

    elif st.session_state.step == 1:
        if st.session_state.user_choice == "Check Ticket Status":
            bot_say("Please enter your ticket ID.")
        elif st.session_state.user_choice == "Submit an Issue":
            bot_say("Please describe your issue in detail.")
        st.session_state.step = 2

    if user_input:
        user_say(user_input)
        if st.session_state.step == 2:
            if st.session_state.user_choice == "Check Ticket Status":
                try:
                    response = requests.get(f"{API_URL}/incidents/{user_input}")
                    if response.status_code == 200:
                        data = response.json()

                        # Extract required parameters from the response
                        name = data.get("requester_name", "Unknown")
                        email = data.get("requester_email", "Unknown")
                        assigned_to_name = data.get("assigned_to_name", "Unknown")
                        assigned_to_email = data.get("assigned_to_email", "Unknown")
                        ticket_status = data.get("state", "Unknown")
                        category = data.get("classified_category", "Unknown")
                        sub_category = data.get("classified_sub_category", "Unknown")

                        # Display the extracted information
                        bot_say(f"✅ Ticket Details:\n- **Email:** {email}\n- **Assigned To:**({assigned_to_email})\n- **Status:** {ticket_status}\n- **Category:** {category}\n- **SubCategory:** {sub_category}")
                    else:
                        bot_say(f"❌ Ticket ID `{user_input}` does not exist.")
                except Exception as e:
                    bot_say(f"⚠️ Error checking status: {e}")
                st.session_state.step = 4
            elif st.session_state.user_choice == "Submit an Issue":
                try:
                    response = requests.post(f"{API_URL}/classifier/getCategorySubCategoryResolution", json={"description": user_input})
                    if response.status_code == 200:
                        data = response.json()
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
                        bot_say("❌ Failed to get resolution.")
                        st.session_state.step = 4
                except Exception as e:
                    bot_say(f"⚠️ Error fetching resolution: {e}")
                    st.session_state.step = 4

    if st.session_state.step == 3 and st.session_state.resolutions:
        if not st.session_state.resolution_feedback_given:
            if not any(m["content"] == "Did this solve your issue?" for m in st.session_state.messages[-3:]):
                bot_say("Did this solve your issue?")

            if st.session_state.resolution_buttons_shown:
                col1, col2 = st.columns(2)
                yes_clicked = col1.button("Yes")
                no_clicked = col2.button("No")

                if yes_clicked:
                    user_say("Yes")
                    st.session_state.resolution_feedback_given = True
                    st.session_state.resolution_buttons_shown = False
                    st.session_state.step = 4
                    bot_say("🎉 That's great, have a good day!")
                    try:
                        payload = {
                            "state": "Resolved",
                            "short_description": "Invalid Incident"
                        }
                        response = requests.post(f"{API_URL}/incidents", json=payload)

                        if response.status_code == 200:
                            data = response.json()
                            ticket_id = data.get("number", "Unknown")
                            bot_say(f"📝 Your issue has been resolved. Ticket `{ticket_id}` has been created for your reference.")
                        else:
                            bot_say(f"❌ Failed to create ticket. Status code: {response.status_code}")
                    except Exception as e:
                        bot_say(f"⚠️ Failed to create ticket: {e}")
                    st.rerun()

                elif no_clicked:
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

    elif st.session_state.step == 5:
        if user_input:
            st.session_state.user_email = user_input
            name = get_employee_name_by_email(user_input)
            if name:
                bot_say(f"Hi, {name}!")
            bot_say("How urgent is this issue?")
            st.session_state.step = 6
            st.rerun()

    elif st.session_state.step == 6:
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

    elif st.session_state.step == 7:
        if not any(m["content"] == "How many people will this issue impact?" for m in st.session_state.messages[-3:]):
            bot_say("How many people will this issue impact?")
        st.session_state.buttons_shown = True
        col1, col2, col3, col4 = st.columns(4)
        def handle_impact_selection(impact):
            st.session_state.people_impacted = impact
            user_say(impact)
            st.session_state.buttons_shown = False
            st.session_state.step = 8  # Transition to step 8
            st.rerun()

        with col1:
            if st.button("Global"):
                handle_impact_selection("Global")
        with col2:
            if st.button("Several Users"):
                handle_impact_selection("Several Users")
        with col3:
            if st.button("Department"):
                handle_impact_selection("Department")
        with col4:
            if st.button("One User"):
                handle_impact_selection("One User")

    elif st.session_state.step == 8:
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

        with col1:
            if st.button("Low"):
                handle_severity_selection("Low")
        with col2:
            if st.button("Medium"):
                handle_severity_selection("Medium")
        with col3:
            if st.button("High"):
                handle_severity_selection("High")

    elif st.session_state.step == 9:
        try:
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
            response = requests.post(f"{API_URL}/classifier/assign-and-create-ticket", json=ticket_payload)

            if response.status_code == 200:
                data = response.json()
                assigned_agent = data.get("assigned_to_name", "Unknown Agent")
                ticket_id = data.get("number", "Unknown Ticket ID")
                assigned_to_email = data.get("assigned_to_email", "Unknown Email")
                bot_say(f"✅ Your ticket has been created and assigned to **{assigned_agent}**.\nYour ticket ID is **{ticket_id}**.\nYou can check your ticket status using your ticket ID. You can reach out to {assigned_to_email}.")
                bot_say("Please provide your feedback on the resolutions provided by the chatbot.")
                st.session_state.step = 10  # Move to feedback step
            else:
                bot_say("❌ Failed to assign agent and create ticket. Please try again later.")
                st.session_state.step = 4
        except Exception as e:
            bot_say(f"⚠️ An error occurred while creating your ticket: {e}")
            st.session_state.step = 4
        st.rerun()

    elif st.session_state.step == 10:
        # Use the global user_input instead of creating a new one
        if user_input:
            user_say(user_input)
            bot_say("Thank you for your feedback")
            st.session_state.step = 4  # Move to final step with buttons
            st.rerun()

    elif st.session_state.step == 4:
        # Only show buttons after feedback is given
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

