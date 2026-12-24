import streamlit as st
import pandas as pd
import os
import theme
from theme import esc, GLASS, HEADING_FONT, MONO_FONT, TEAL, ORANGE, AMBER, BLUE, TEXT, TEXT_STRONG, TEXT_SOFT, TEXT_DIM, TEXT_MUTED
from dashboard_data import topic_rows, heatmap_grid, heatmap_range, cluster_summaries, agent_rows, sla_rows, rating_summary, kpi_tiles

RISK_COLOURS = {"High": ORANGE, "Medium": AMBER, "Low": TEAL}
PREDICTED = "rgba(252,211,77,0.85)"
SLA_SUBTITLE = "Average hours to resolve, as a share of each priority's own SLA target"
PANEL = f"border-radius: 20px; padding: 22px; box-sizing: border-box; display: flex; flex-direction: column; gap: 18px; min-width: 0; {GLASS}"

@st.cache_data
def load_data():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    topic_df = pd.read_csv(os.path.join(base_dir, 'incident_topics.csv'))
    temporal_df = pd.read_csv(os.path.join(base_dir, 'temporal_clusters.csv'))
    burnout_df = pd.read_csv(os.path.join(base_dir, 'agent_burnout_predictions.csv'))
    resolution_df = pd.read_csv(os.path.join(base_dir, 'resolution_time_with_priority.csv'))
    satisfaction_df = pd.read_csv(os.path.join(base_dir, 'customer_feedback_sentiment.csv'), usecols=['Satisfaction Rating'])
    return topic_df, temporal_df, burnout_df, resolution_df, satisfaction_df

####################### PIECES #######################

def panel_head(title, sub, right=""):
    return (
        f'<div style="display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap">'
        f'<div style="display: flex; flex-direction: column; gap: 4px"><h2 style="margin: 0; padding: 0; {HEADING_FONT}; font-size: 18px; '
        f'font-weight: 600; color: {TEXT_STRONG}">{esc(title)}</h2><span style="font-size: 13px; color: {TEXT_DIM}">{esc(sub)}</span></div>'
        f'{right}</div>'
    )

def bar_row(label, width, colour, value, title="", label_cols="minmax(120px, 310px)", value_cols="96px", wide=False):
    css_class = "it-bar-wide" if wide else "it-bar"
    return (
        f'<div title="{esc(title)}" class="{css_class}" style="display: grid; grid-template-columns: {label_cols} minmax(0, 1fr) {value_cols}; align-items: center; gap: 16px">'
        f'<span style="font-size: 14px; color: {TEXT}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">{esc(label)}</span>'
        f'<div style="height: 12px; border-radius: 6px; background: rgba(255,255,255,0.05)">'
        f'<div style="height: 12px; border-radius: 6px; width: {width:.1f}%; background: {colour}"></div></div>'
        f'<span style="{MONO_FONT}; font-size: 12px; color: {TEXT_SOFT}; text-align: right">{esc(value)}</span></div>'
    )

def panel_row(left, right):
    """Two panels of equal height that stack when there isn't room for both."""
    return f'<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr)); gap: 16px">{left}{right}</div>'

def kpi_section(tiles):
    items = "".join(
        f'<div style="flex: 1 1 220px; border-radius: 18px; padding: 18px 20px; display: flex; flex-direction: column; gap: 8px; {GLASS}">'
        f'<span style="font-size: 13px; color: {TEXT_DIM}">{esc(t["label"])}</span>'
        f'<span style="{HEADING_FONT}; font-size: 32px; font-weight: 600; letter-spacing: -0.02em; color: {TEXT_STRONG}">{esc(t["value"])}</span>'
        f'<span style="font-size: 12px; color: {"#FDBA74" if t["warn"] else TEXT_DIM}">{esc(t["note"])}</span></div>'
        for t in tiles
    )
    return f'<div style="display: flex; flex-wrap: wrap; gap: 16px">{items}</div>'

def topics_section(rows):
    bars = "".join(
        bar_row(r["name"], r["width"], TEAL if r["rank"] < 3 else f"rgba(94,234,212,{0.75 - r['rank'] * 0.04:.2f})",
                f"{r['count']:,} · {r['pct']:.1f}%", title=r["raw"], wide=True)
        for r in rows
    )
    right = f'<span style="font-size: 12px; color: {TEXT_MUTED}">Incidents · share of all</span>'
    return (
        f'<section class="it-panel" aria-label="Top 10 incident topics" style="{PANEL}">'
        f'{panel_head("Top 10 incident topics", "Grouped by topic modelling on incident descriptions", right)}'
        f'<div style="display: flex; flex-direction: column; gap: 10px">{bars}</div></section>'
    )

def heat_colour(level):
    return f"rgba(94,234,212,{0.08 + 0.84 * level:.2f})"

def heatmap_section(grid, clusters):
    low, high = heatmap_range(grid)
    scale = (
        f'<div style="display: flex; align-items: center; gap: 8px; {MONO_FONT}; font-size: 11px; color: {TEXT_DIM}"><span>{low:,}</span>'
        f'<span aria-hidden="true" style="width: 90px; height: 8px; border-radius: 4px; background: linear-gradient(90deg, {heat_colour(0)}, {heat_colour(1)})"></span>'
        f'<span>{high:,} incidents</span></div>'
    )
    rows = "".join(
        f'<div style="display: grid; grid-template-columns: 40px minmax(0, 1fr); align-items: center; gap: 10px">'
        f'<span style="font-size: 12px; color: {TEXT_DIM}">{r["day"]}</span>'
        f'<div style="display: grid; grid-template-columns: repeat({len(r["cells"])}, minmax(0, 1fr)); gap: 4px">'
        + "".join(
            f'<div title="{r["day"]} {c["start"]:02d}:00 to {c["start"] + 24 // len(r["cells"]):02d}:00 · {c["count"]:,} incidents" style="height: 28px; border-radius: 5px; '
            f'background: {heat_colour(c["level"])}"></div>'
            for c in r["cells"]
        )
        + "</div></div>"
        for r in grid
    )
    ticks = "".join(f"<span>{h:02d}</span>" for h in range(0, 24, 4))
    axis = (
        f'<div style="display: grid; grid-template-columns: 40px minmax(0, 1fr); gap: 10px"><span></span>'
        f'<div style="display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); {MONO_FONT}; font-size: 11px; color: {TEXT_MUTED}">{ticks}</div></div>'
    )
    cluster_cards = "".join(
        f'<div title="{k["count"]:,} incidents" style="border-radius: 12px; padding: 10px 12px; display: flex; flex-direction: column; gap: 3px; '
        f'background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08)">'
        f'<span style="font-size: 13px; font-weight: 500; color: {TEXT}">{esc(k["name"])}</span>'
        f'<span style="font-size: 12px; color: {TEXT_DIM}">{k["share"]:.0f}% of incidents</span></div>'
        for k in clusters
    )
    return (
        f'<section class="it-panel" aria-label="Temporal patterns of incidents" style="{PANEL}; height: 100%">'
        f'{panel_head("When incidents happen", "Volume by weekday and time of day, with clustered patterns", scale)}'
        f'<div style="display: flex; flex-direction: column; gap: 6px">{rows}{axis}</div>'
        f'<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 10px">{cluster_cards}</div></section>'
    )

def burnout_section(agents, total_agents):
    bars = "".join(
        bar_row(a["name"], a["width"], RISK_COLOURS[a["risk"]], f"{a['count']:,}", title=f"{a['name']} · {a['count']:,} tickets · {a['risk']} risk",
                label_cols="72px", value_cols="48px")
        for a in agents
    )
    levels = [lvl for lvl in ("High", "Medium", "Low") if any(a["risk"] == lvl for a in agents)]
    sub = "Ticket load per agent, coloured by predicted risk"
    if total_agents > len(agents):
        sub += f" · busiest {len(agents)} of {total_agents}"
    return (
        f'<section class="it-panel" aria-label="Agent burnout risk" style="{PANEL}; height: 100%">{panel_head("Agent burnout risk", sub)}'
        f'<div style="display: flex; flex-direction: column; justify-content: space-between; gap: 10px; flex: 1 1 auto">{bars}</div>'
        f'{theme.legend([(f"{lvl} risk", RISK_COLOURS[lvl]) for lvl in levels])}</section>'
    )

def sla_bar(label, pct, width, over, colour):
    note = f"{pct:.0f}% {label}" + (" · over" if over else "")
    return (
        f'<div style="height: 10px; border-radius: 5px; width: {width:.1f}%; background: {colour}"></div>',
        f'<span style="font-size: 12px; line-height: 16px; color: {"#FDBA74" if over else TEXT_DIM}">{note}</span>',
    )

def sla_section(rows):
    lines = ""
    for r in rows:
        actual, actual_note = sla_bar("actual", r["actual_pct"], r["actual_width"], r["actual_over"], BLUE)
        predicted, predicted_note = sla_bar("predicted", r["predicted_pct"], r["predicted_width"], r["predicted_over"], PREDICTED)
        lines += (
            f'<div title="{r["tickets"]:,} tickets" class="it-bar-sla" style="display: grid; grid-template-columns: 100px minmax(0, 1fr) 138px; align-items: center; gap: 16px">'
            f'<div style="display: flex; flex-direction: column; gap: 2px"><span style="font-size: 14px; color: {TEXT}">{esc(r["name"])}</span>'
            f'<span style="font-size: 12px; color: {TEXT_MUTED}">SLA {esc(r["sla"])}</span></div>'
            f'<div style="position: relative; display: flex; flex-direction: column; gap: 6px; padding: 4px 0">{actual}{predicted}'
            f'<div aria-hidden="true" style="position: absolute; top: -4px; bottom: -4px; left: {r["target_at"]:.1f}%; width: 2px; '
            f'border-radius: 1px; background: {ORANGE}"></div></div>'
            f'<div style="display: flex; flex-direction: column; text-align: right">{actual_note}{predicted_note}</div></div>'
        )
    return (
        f'<section class="it-panel" aria-label="Resolution time against SLA" style="{PANEL}; height: 100%">'
        f'{panel_head("Resolution time against SLA", SLA_SUBTITLE)}'
        f'<div style="display: flex; flex-direction: column; gap: 16px">{lines}</div>'
        f'{theme.legend([("Actual", BLUE), ("Predicted", PREDICTED), ("SLA target", ORANGE)])}</section>'
    )

def satisfaction_section(summary):
    colours = [TEAL, "rgba(94,234,212,0.7)", "rgba(255,255,255,0.35)", "rgba(251,146,60,0.75)", ORANGE]
    bars = "".join(
        bar_row(r["label"], r["width"], colours[i], f"{r['pct']:.1f}%", title=f"{r['count']:,} ratings",
                label_cols="56px", value_cols="52px")
        for i, r in enumerate(summary["rows"])
    )
    return (
        f'<section class="it-panel" aria-label="Customer satisfaction" style="{PANEL}; height: 100%">'
        f'{panel_head("Customer satisfaction", "Ratings left after tickets were closed")}'
        f'<div style="display: flex; align-items: baseline; gap: 10px"><span style="{HEADING_FONT}; font-size: 40px; font-weight: 600; '
        f'letter-spacing: -0.02em; color: {TEXT_STRONG}">{summary["average"]:.1f}</span>'
        f'<span style="font-size: 14px; color: {TEXT_DIM}">average from {summary["total"]:,} ratings</span></div>'
        f'<div style="display: flex; flex-direction: column; gap: 10px">{bars}</div></section>'
    )

def html(block):
    st.markdown(block, unsafe_allow_html=True)

####################### PAGE #######################

def render_dashboard():
    html(
        f'<div style="display: flex; flex-direction: column; gap: 6px; margin-bottom: 8px">'
        f'<span style="font-size: 12px; letter-spacing: 0.12em; text-transform: uppercase; color: {TEXT_MUTED}">Dashboard</span>'
        f'<h1 style="margin: 0; padding: 0; {HEADING_FONT}; font-size: 32px; font-weight: 600; letter-spacing: -0.02em; color: {TEXT_STRONG}">Incident analysis</h1>'
        f'<p style="margin: 0; font-size: 15px; color: {TEXT_DIM}">Where incidents come from, who is carrying them, and how resolution tracks against SLA.</p></div>'
    )

    # 1. Load Data
    with st.spinner("Loading dashboard data..."):
        topic_df, temporal_df, burnout_df, resolution_df, satisfaction_df = load_data()

    sla = sla_rows(resolution_df)

    # 2. Headline numbers and topics
    html(kpi_section(kpi_tiles(topic_df, resolution_df, burnout_df, sla)))
    html(topics_section(topic_rows(topic_df)))

    # 3. When incidents happen, and who is carrying them
    html(panel_row(heatmap_section(heatmap_grid(temporal_df), cluster_summaries(temporal_df)),
                   burnout_section(agent_rows(burnout_df), len(burnout_df))))

    # 4. SLA and satisfaction
    html(panel_row(sla_section(sla), satisfaction_section(rating_summary(satisfaction_df))))

if __name__ == "__main__":
    st.set_page_config(page_title="Incident Dashboard", layout="wide")
    from ui_components import inject_chatbot_css
    inject_chatbot_css("Dashboard")
    render_dashboard()
