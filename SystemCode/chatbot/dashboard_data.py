"""Shapes the analysis CSVs into rows for the incident dashboard.

No Streamlit in here, so every number on the dashboard can be unit tested.
"""

import math
import re
import pandas as pd

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
RATING_ORDER = ["5 stars", "4 stars", "3 stars", "2 stars", "1 star"]
RISK_LEVELS = {1: "High", 0: "Low", "1": "High", "0": "Low"}

####################### HELPERS #######################

def pretty_topic(description):
    """'0_ready_not_node_infrastructure' -> 'Ready not node infrastructure'."""
    words = re.sub(r"^\d+_", "", str(description)).replace("_", " ").strip()
    return words[:1].upper() + words[1:] if words else "Unlabelled topic"

def priority_name(priority):
    """'3 - Moderate' -> '3 · Moderate'."""
    return re.sub(r"\s*-\s*", " · ", str(priority), count=1)

def hours_label(hours):
    return f"{hours:g} h"

def risk_level(value):
    if value in RISK_LEVELS:
        return RISK_LEVELS[value]
    text = str(value).strip().capitalize()
    return text if text in ("High", "Medium", "Low") else "Low"

####################### SECTIONS #######################

def topic_rows(topic_df, n=10):
    top = topic_df.sort_values("Incident Count", ascending=False).head(n)
    peak = top["Incident Count"].max() or 1
    return [
        {
            "name": pretty_topic(r["Topic Description"]),
            "raw": str(r["Topic Description"]),
            "count": int(r["Incident Count"]),
            "pct": float(r["Percentage"]),
            "width": r["Incident Count"] / peak * 100,
            "rank": i,
        }
        for i, (_, r) in enumerate(top.iterrows())
    ]

def heatmap_grid(temporal_df, buckets=12):
    """Incident counts by weekday (rows, Mon first) and time of day (2-hour columns)."""
    size = 24 // buckets
    counts = (
        pd.crosstab(temporal_df["Weekday"], temporal_df["Hour"] // size)
        .reindex(index=range(7), columns=range(buckets), fill_value=0)
    )
    peak = counts.values.max() or 1
    return [
        {"day": DAYS[d], "cells": [{"count": int(c), "level": c / peak, "start": b * size} for b, c in enumerate(counts.loc[d])]}
        for d in range(7)
    ]

def cluster_summaries(temporal_df):
    total = len(temporal_df) or 1
    rows = []
    for label, group in temporal_df.groupby("Temporal Cluster Label"):
        rows.append({
            "name": str(label),
            "share": len(group) / total * 100,
            "peak_hour": int(group["Hour"].mode().iloc[0]),
            "peak_day": DAYS[int(group["Weekday"].mode().iloc[0]) % 7],
        })
    return sorted(rows, key=lambda r: -r["share"])

def agent_rows(burnout_df, n=12):
    top = burnout_df.sort_values("Ticket Count", ascending=False).head(n)
    peak = top["Ticket Count"].max() or 1
    return [
        {"name": str(r["Agent"]), "count": int(r["Ticket Count"]), "height": r["Ticket Count"] / peak, "risk": risk_level(r["Burnout Risk"])}
        for _, r in top.iterrows()
    ]

def sla_rows(resolution_df):
    """Average actual and predicted hours per priority, each as a share of that priority's own SLA."""
    grouped = resolution_df.groupby("Priority").agg(
        sla=("SLA Hours", "mean"),
        actual=("Actual Resolution Time (Hours)", "mean"),
        predicted=("Predicted Resolution Time (Hours)", "mean"),
        tickets=("SLA Hours", "size"),
    ).sort_index()
    rows = []
    for priority, g in grouped.iterrows():
        actual_pct = g["actual"] / g["sla"] * 100 if g["sla"] else 0
        predicted_pct = g["predicted"] / g["sla"] * 100 if g["sla"] else 0
        rows.append({
            "name": priority_name(priority),
            "sla": hours_label(g["sla"]),
            "actual_pct": actual_pct,
            "predicted_pct": predicted_pct,
            "tickets": int(g["tickets"]),
            "breach": predicted_pct > 100 or actual_pct > 100,
        })
    # Leave headroom past the SLA line so an overrun still shows; 140% keeps the line at 5/7 of the track.
    scale = max(140, math.ceil(max([r["actual_pct"] for r in rows] + [r["predicted_pct"] for r in rows] + [0]) / 10) * 10)
    for r in rows:
        r["actual_width"] = min(100, r["actual_pct"] / scale * 100)
        r["predicted_width"] = min(100, r["predicted_pct"] / scale * 100)
        r["target_at"] = 100 / scale * 100
    return rows

def rating_summary(satisfaction_df):
    counts = satisfaction_df["Satisfaction Rating"].value_counts().reindex(RATING_ORDER, fill_value=0)
    total = int(counts.sum())
    stars = {label: 5 - i for i, label in enumerate(RATING_ORDER)}
    average = sum(stars[k] * v for k, v in counts.items()) / total if total else 0
    peak = counts.max() or 1
    rows = [
        {"label": k, "count": int(v), "pct": v / total * 100 if total else 0, "width": v / peak * 100}
        for k, v in counts.items()
    ]
    return {"average": average, "total": total, "rows": rows}

def kpi_tiles(topic_df, resolution_df, burnout_df, sla):
    predicted = resolution_df["Predicted Resolution Time (Hours)"]
    actual = resolution_df["Actual Resolution Time (Hours)"]
    breach_share = (predicted > resolution_df["SLA Hours"]).mean() * 100 if len(resolution_df) else 0
    worst = max(sla, key=lambda r: r["predicted_pct"]) if sla else None
    agents = agent_rows(burnout_df, n=len(burnout_df))
    high = [a["name"] for a in agents if a["risk"] == "High"]

    if worst and worst["predicted_pct"] > 100:
        worst_note = f"{worst['name'].split(' · ')[-1]} tickets run {worst['predicted_pct'] - 100:.0f}% over"
    elif worst:
        worst_note = f"Tightest: {worst['name'].split(' · ')[-1]} at {worst['predicted_pct']:.0f}% of SLA"
    else:
        worst_note = ""

    return [
        {"label": "Incidents analysed", "value": f"{len(resolution_df):,}", "note": f"Across {len(topic_df):,} topics", "warn": False},
        {"label": "Predicted SLA breaches", "value": f"{breach_share:.1f}%", "note": worst_note, "warn": bool(worst and worst["predicted_pct"] > 100)},
        {"label": "Average resolution", "value": f"{actual.mean():.0f} h" if len(actual) else "n/a",
         "note": f"Predicted within {(predicted - actual).abs().mean():.0f} h of actual" if len(actual) else "", "warn": False},
        {"label": "Agents at high burnout risk", "value": f"{len(high)} of {len(agents)}",
         "note": ", ".join(high[:3]) + (f" and {len(high) - 3} more" if len(high) > 3 else "") if high else "No one flagged",
         "warn": bool(high)},
    ]
