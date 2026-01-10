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