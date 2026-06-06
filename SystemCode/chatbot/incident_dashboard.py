import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

@st.cache_data
def load_data():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    topic_df = pd.read_csv(os.path.join(base_dir, 'incident_topics.csv'))
    temporal_df = pd.read_csv(os.path.join(base_dir, 'temporal_clusters.csv'))
    burnout_df = pd.read_csv(os.path.join(base_dir, 'agent_burnout_predictions.csv'))
    resolution_df = pd.read_csv(os.path.join(base_dir, 'resolution_time_with_priority.csv'))
    satisfaction_df = pd.read_csv(os.path.join(base_dir, 'customer_feedback_sentiment.csv'))
    return topic_df, temporal_df, burnout_df, resolution_df, satisfaction_df

def inject_dashboard_css():
    st.markdown("""
        <style>
            /* Modern UI styling for the dashboard */
            h1, h2, h3, h4 {
                font-family: 'Inter', sans-serif;
                font-weight: 600;
                color: #1F2937;
            }
            .stPlotlyChart {
                background: white;
                border-radius: 12px;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
                padding: 10px;
                margin-bottom: 24px;
            }
            .stApp {
                background-color: #F3F4F6;
            }
        </style>
    """, unsafe_allow_html=True)

def render_dashboard():
    inject_dashboard_css()
    
    st.title("📊 Incident Analysis Dashboard")
    st.markdown("Actionable insights into IT incident management and resolution performance.")

    # 1. Load Data
    with st.spinner("Loading dashboard data..."):
        topic_df, temporal_df, burnout_df, resolution_df, satisfaction_df = load_data()

    # 2. Incident Topic Analysis (Top 10 Topics)
    st.subheader("Top 10 Incident Topics")
    top_10_topics = topic_df.sort_values(by='Incident Count', ascending=False).head(10)
    fig_topic = px.bar(top_10_topics,
                       x='Topic Description',
                       y='Incident Count',
                       hover_data=['Percentage'],
                       labels={'Incident Count':'Number of Incidents'},
                       color='Incident Count',
                       color_continuous_scale='Blues')
    fig_topic.update_layout(showlegend=False)
    st.plotly_chart(fig_topic, use_container_width=True)

    # 3. Temporal Patterns of Incidents
    st.subheader("Temporal Patterns of Incidents")
    fig_temporal = px.scatter_3d(
        temporal_df,
        x='Hour', y='Weekday', z='Month',
        color='Temporal Cluster Label',
        title='Temporal Clustering of Incidents',
        color_continuous_scale='Viridis'
    )
    fig_temporal.update_layout(height=600)
    st.plotly_chart(fig_temporal, use_container_width=True)

    # 4. Agent Burnout Risk
    st.subheader("Agent Burnout Risk Analysis")
    fig_burnout = px.bar(burnout_df,
                         x='Agent', y='Ticket Count', color='Burnout Risk',
                         labels={'Ticket Count':'Number of Tickets'},
                         color_discrete_map={"High": "#EF4444", "Medium": "#F59E0B", "Low": "#10B981"})
    st.plotly_chart(fig_burnout, use_container_width=True)

    # 5. Resolution Time Predictions
    st.subheader("Resolution Time vs SLA Analysis")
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
                         title='Predicted vs Actual Resolution Times by Priority')

    for sla_hour in resolution_df['SLA Hours'].unique():
        fig_sla.add_shape(
            type="line",
            x0=0, y0=sla_hour, x1=max(resolution_df['Actual Resolution Time (Hours)']),
            y1=sla_hour,
            line=dict(dash='dash', width=1, color='gray'),
            name=f'SLA {sla_hour} hrs'
        )
    fig_sla.update_layout(height=500)
    st.plotly_chart(fig_sla, use_container_width=True)

    # Enhanced SLA Comparison
    st.subheader("Comparison of SLA, Predicted, and Actual Resolution Times")
    resolution_df_sorted = resolution_df.sort_values('SLA Hours')
    fig_compare = go.Figure()
    fig_compare.add_trace(go.Bar(
        x=resolution_df_sorted.index,
        y=resolution_df_sorted['Actual Resolution Time (Hours)'],
        name='Actual Time',
        marker_color='#60A5FA'
    ))
    fig_compare.add_trace(go.Bar(
        x=resolution_df_sorted.index,
        y=resolution_df_sorted['Predicted Resolution Time (Hours)'],
        name='Predicted Time',
        marker_color='#FBBF24'
    ))
    fig_compare.add_trace(go.Scatter(
        x=resolution_df_sorted.index,
        y=resolution_df_sorted['SLA Hours'],
        mode='lines+markers',
        name='SLA Target',
        line=dict(color='#EF4444', dash='dash'),
        marker=dict(size=6)
    ))
    fig_compare.update_layout(
        barmode='group',
        xaxis_title='Incident Index',
        yaxis_title='Hours',
        height=500,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_compare, use_container_width=True)

    # 6. Customer Satisfaction Analysis
    st.subheader("Customer Satisfaction Distribution")
    rating_order = ['5 stars', '4 stars', '3 stars', '2 stars', '1 star']
    rating_counts = satisfaction_df['Satisfaction Rating'].value_counts().reindex(rating_order).reset_index()
    rating_counts.columns = ['Rating', 'Count']
    rating_counts['Percentage'] = (rating_counts['Count'] / rating_counts['Count'].sum()) * 100

    fig_rating = px.bar(
        rating_counts,
        x='Percentage',
        y='Rating',
        orientation='h',
        text='Percentage',
        color='Rating',
        color_discrete_map={
            '5 stars': '#10B981', '4 stars': '#34D399', 
            '3 stars': '#FBBF24', '2 stars': '#F87171', '1 star': '#EF4444'
        },
        labels={'Percentage': 'Percentage (%)', 'Rating': 'Rating'},
        title="Overall Satisfaction (5-star to 1-star)"
    )
    fig_rating.update_layout(yaxis={'categoryorder':'array', 'categoryarray': rating_order}, showlegend=False, height=400)
    fig_rating.update_traces(texttemplate='%{text:.1f}%', textposition='inside')
    st.plotly_chart(fig_rating, use_container_width=True)

if __name__ == "__main__":
    st.set_page_config(page_title="Incident Dashboard", layout="wide")
    render_dashboard()