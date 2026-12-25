"""Dark glass theme for the IntelliTicket Streamlit UI.

Everything here returns plain HTML/CSS strings, so it can be tested without
Streamlit. HTML is emitted on a single line on purpose: Streamlit's markdown
renderer turns blank lines and indented lines inside raw HTML into code blocks.
"""

import html
import re
from datetime import datetime, timezone

####################### TOKENS #######################

TEAL = "#5EEAD4"
TEAL_INK = "#062A26"
INDIGO = "#818CF8"
ORANGE = "#FB923C"
AMBER = "#FCD34D"
BLUE = "#60A5FA"

TEXT = "#E6EAF2"
TEXT_STRONG = "#F4F7FB"
TEXT_SOFT = "#C9D0DC"
TEXT_DIM = "#A7B0C0"
TEXT_MUTED = "#8C96A8"

GLASS = (
    "background: rgba(255,255,255,0.045); border: 1px solid rgba(255,255,255,0.09); "
    "backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px)"
)
DIVIDER = "1px solid rgba(255,255,255,0.07)"
HEADING_FONT = "font-family: 'Space Grotesk', sans-serif"
MONO_FONT = "font-family: 'JetBrains Mono', monospace"

####################### ICONS #######################

def _svg(paths, size=18, stroke="currentColor", width=1.8):
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{stroke}" '
        f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>'
    )

MARK = _svg(
    '<path d="M4 7a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-2a2 2 0 0 0 0-4z"></path>'
    '<path d="M10 9.5l1.6 1.6L14.5 8"></path>',
    stroke=TEAL,
)
ICON_CHAT = _svg('<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"></path>')
ICON_CHART = _svg('<path d="M4 20V10"></path><path d="M10 20V4"></path><path d="M16 20v-7"></path><path d="M22 20H2"></path>')
ICON_CHECK = _svg('<path d="M5 12.5l4.5 4.5L19 7.5"></path>', size=20, width=2.2)
ICON_SEARCH = _svg('<circle cx="11" cy="11" r="6.5"></circle><path d="M20 20l-4.2-4.2"></path>', size=20)
ICON_WRITE = _svg('<path d="M4 20h4L19 9l-4-4L4 16z"></path><path d="M13.5 6.5l4 4"></path>', size=20)
ICON_CLOCK = _svg('<circle cx="12" cy="12" r="9"></circle><path d="M12 7v5l3 2"></path>', size=16, stroke=TEXT_MUTED)

####################### TEXT HELPERS #######################

def esc(value, newline=" "):
    """Escape anything that came from a user, the API or a CSV.

    Newlines never reach the output: a blank line ends the raw-HTML block, and Streamlit
    would run whatever follows as markdown (headings, remote images).
    """
    return newline.join(html.escape("" if value is None else str(value)).splitlines())

def md_inline(text):
    """Escape text, then bring back the little markdown the bot messages and suggestions use."""
    out = esc(text, newline="<br>")
    # Only http(s) links, and no quotes, backticks or asterisks in the URL, so nothing below can break out of the href.
    out = re.sub(r"\[([^\[\]]+)\]\((https?://[^\s()`*]+)\)", rf'<a href="\2" target="_blank" rel="noopener noreferrer" style="color: {TEAL}">\1</a>', out)
    out = re.sub(r"\*\*(.+?)\*\*", rf'<strong style="color: {TEXT_STRONG}">\1</strong>', out)
    out = re.sub(r"`([^`]+)`", rf'<code style="{MONO_FONT}; font-size: 13px; color: {TEAL}; background: none; padding: 0">\1</code>', out)
    # Some suggestions in the dataset open a code span and never close it.
    return out.replace("`", "")

def label_or_none(value):
    """The classifier says 'No matching category...' when it is unsure. Treat that as no label at all."""
    text = str(value or "").strip()
    return None if not text or text.lower().startswith("no matching") else text

def initials(name):
    parts = [p for p in re.split(r"[\s._-]+", str(name or "")) if p]
    if not parts:
        return "?"
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()

def first_name(name):
    parts = str(name or "").split()
    return parts[0] if parts else ""

def greeting(now=None):
    hour = (now or datetime.now()).hour
    if hour < 12:
        return "Good morning"
    if hour < 18:
        return "Good afternoon"
    return "Good evening"

def parse_resolution(text):
    """Split one classifier suggestion into a title and steps.

    The classifier returns items shaped like
    ``1. **Check Permissions**: Ensure that ... This can be done by ...``
    and sometimes ``2. **Ping the Host**: - Open a terminal ... - Run ...``.
    """
    raw = re.sub(r"\s+", " ", str(text or "")).strip()
    match = re.match(r"^(?:\d+\.\s*)?\*\*(.+?)\*\*\s*:?\s*(.*)$", raw)
    if match:
        title, body = match.group(1).strip().rstrip(":"), match.group(2).strip()
    else:
        title, body = "", raw

    if " - " in f" {body}":
        steps = [s.strip() for s in re.split(r"(?:^|\s)-\s+", body) if s.strip()]
    else:
        steps = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", body) if s.strip()]

    if not title:
        title = steps.pop(0) if len(steps) > 1 else "Try this fix"
    return {"title": title, "steps": steps}

def format_when(value):
    """'2026-12-18T09:42:00' -> '18 Dec 2026, 09:42'. Unknown formats pass through."""
    if not value:
        return "Not recorded"
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return str(value)
    return dt.strftime("%d %b %Y, %H:%M").lstrip("0")

def time_ago(value, now=None):
    """'2 hours ago'. The backend stores local times without an offset, so read those as local."""
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return ""
    seconds = ((now or datetime.now(timezone.utc)).astimezone() - dt.astimezone()).total_seconds()
    if seconds < 0:
        return ""
    for unit, size in (("year", 365 * 86400), ("month", 30 * 86400), ("day", 86400), ("hour", 3600), ("minute", 60)):
        if seconds >= size:
            n = int(seconds // size)
            return f"{n} {unit}{'s' if n != 1 else ''} ago"
    return "just now"

####################### SMALL PIECES #######################

STATE_TONES = {
    "teal": ("#CFFAF3", "rgba(94,234,212,0.12)", "rgba(94,234,212,0.3)", TEAL),
    "orange": ("#FCD9A8", "rgba(251,146,60,0.14)", "rgba(251,146,60,0.32)", ORANGE),
    "grey": (TEXT_SOFT, "rgba(255,255,255,0.06)", "rgba(255,255,255,0.14)", TEXT_MUTED),
}

def state_tone(state):
    s = str(state or "").lower()
    if any(k in s for k in ("progress", "hold", "await")):
        return "orange"
    if any(k in s for k in ("cancel", "unknown")) or not s:
        return "grey"
    return "teal"

def state_pill(state):
    fg, bg, bd, dot = STATE_TONES[state_tone(state)]
    return (
        f'<span style="display: inline-flex; align-items: center; gap: 8px; padding: 6px 12px; border-radius: 999px; '
        f'font-size: 13px; font-weight: 500; color: {fg}; background: {bg}; border: 1px solid {bd}">'
        f'<span aria-hidden="true" style="width: 7px; height: 7px; border-radius: 50%; background: {dot}"></span>{esc(state or "Unknown")}</span>'
    )

def category_pill(category, subcategory=None):
    sub = f' <span aria-hidden="true" style="color: {TEXT_MUTED}">›</span> {esc(subcategory)}' if subcategory else ""
    return (
        f'<span style="display: inline-block; padding: 6px 12px; border-radius: 16px; line-height: 1.4; '
        f'font-size: 13px; font-weight: 500; color: #C7D2FE; background: rgba(129,140,248,0.14); '
        f'border: 1px solid rgba(129,140,248,0.32)">{esc(category)}{sub}</span>'
    )

def tag(text):
    return (
        f'<span style="padding: 5px 10px; border-radius: 8px; font-size: 12px; font-weight: 500; color: {TEXT_SOFT}; '
        f'background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.1)">{esc(text)}</span>'
    )

def ticket_id(value, size=13):
    return f'<span style="{MONO_FONT}; font-size: {size}px; letter-spacing: 0.04em; color: {TEAL}">{esc(value)}</span>'

def field(label, value, mono=False):
    font = f"{MONO_FONT}; font-size: 13px" if mono else "font-size: 14px"
    return (
        f'<div style="display: flex; flex-direction: column; gap: 4px; min-width: 0">'
        f'<span style="font-size: 12px; color: {TEXT_MUTED}">{esc(label)}</span>'
        f'<span style="{font}; color: {TEXT}; overflow-wrap: anywhere">{esc(value)}</span></div>'
    )

def legend(items):
    keys = "".join(
        f'<span style="display: inline-flex; align-items: center; gap: 6px">'
        f'<span aria-hidden="true" style="width: 10px; height: 10px; border-radius: 3px; background: {colour}"></span>{esc(label)}</span>'
        for label, colour in items
    )
    return f'<div style="display: flex; flex-wrap: wrap; gap: 14px; font-size: 12px; color: {TEXT_DIM}">{keys}</div>'

def card(head, body, foot="", accent=False):
    shell = (
        "background: rgba(94,234,212,0.07); border: 1px solid rgba(94,234,212,0.28); backdrop-filter: blur(18px)"
        if accent else GLASS
    )
    head_html = f'<div style="padding: 16px 20px; border-bottom: {DIVIDER}">{head}</div>' if head else ""
    foot_html = (
        f'<div style="padding: 14px 20px; border-top: {DIVIDER}; font-size: 13px; line-height: 1.5; color: {TEXT_DIM}">{foot}</div>'
        if foot else ""
    )
    return f'<div style="border-radius: 18px; overflow: hidden; {shell}">{head_html}{body}{foot_html}</div>'

####################### CHAT MESSAGES #######################

def bubble(text):
    return (
        f'<p style="margin: 0; padding: 12px 16px; border-radius: 4px 16px 16px 16px; font-size: 15px; line-height: 1.55; '
        f'color: {TEXT}; align-self: flex-start; {GLASS}">{md_inline(text)}</p>'
    )

def bot_message(text, extra=""):
    content = (bubble(text) if text else "") + extra
    return (
        f'<div class="it-msg" style="display: flex; gap: 12px; align-items: flex-start; max-width: 640px">'
        f'<div aria-hidden="true" style="flex: 0 0 32px; height: 32px; border-radius: 10px; display: flex; '
        f'align-items: center; justify-content: center; {GLASS}">{MARK}</div>'
        f'<div style="display: flex; flex-direction: column; gap: 10px; min-width: 0; flex: 1 1 auto">{content}</div></div>'
    )

def user_message(text, mono=False):
    font = f"{MONO_FONT}; font-size: 14px; letter-spacing: 0.02em" if mono else "font-size: 15px"
    return (
        f'<div class="it-msg" style="display: flex; justify-content: flex-end">'
        f'<p style="margin: 0; max-width: 520px; padding: 12px 16px; border-radius: 16px 4px 16px 16px; line-height: 1.55; '
        f'color: #EFFFFB; background: rgba(94,234,212,0.13); border: 1px solid rgba(94,234,212,0.28); overflow-wrap: anywhere; {font}">{esc(text, newline="<br>")}</p></div>'
    )

def looks_like_ticket_id(text):
    return bool(re.fullmatch(r"[A-Za-z]{2,5}\d{4,}", str(text or "").strip()))

def looks_like_email(text):
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", str(text or "").strip()))

####################### CHAT CARDS #######################

def status_card(data, now=None):
    number = data.get("number") or "Ticket"
    title = data.get("short_description") or data.get("description") or "Incident"
    if len(title) > 90:
        title = title[:87].rstrip() + "..."
    assignee = data.get("assigned_to_name")
    assignee_email = data.get("assigned_to_email")
    finished = str(data.get("state") or "").lower() in ("resolved", "closed", "cancelled")
    assigned = " · ".join(v for v in (assignee, assignee_email) if v) or ("Not recorded" if finished else "Not assigned yet")
    requester = data.get("requester_email") or data.get("requester_name") or "Not recorded"

    head = (
        f'<div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap">'
        f'<div style="display: flex; flex-direction: column; gap: 4px">{ticket_id(number)}'
        f'<span style="{HEADING_FONT}; font-size: 18px; font-weight: 600; color: {TEXT_STRONG}">{esc(title)}</span></div>'
        f'{state_pill(data.get("state"))}</div>'
    )
    body = (
        f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px 24px; padding: 18px 20px">'
        f'{field("Requester", requester)}{field("Assigned to", assigned)}'
        f'{field("Category", label_or_none(data.get("classified_category")) or "Unclassified")}'
        f'{field("Sub-category", label_or_none(data.get("classified_sub_category")) or "Unclassified")}'
        f'{field("Opened", format_when(data.get("created_at")))}'
        f'{field("Priority", data.get("priority") or "Not set")}</div>'
    )
    bits = []
    ago = time_ago(data.get("updated_at") or data.get("created_at"), now)
    if ago:
        bits.append(f"Last update {ago}")
    if assignee_email and not finished:
        bits.append(f"reach {assignee or 'your agent'} by email for anything urgent")
    note = " · ".join(bits)
    foot = (
        f'<div style="display: flex; align-items: center; gap: 10px">{ICON_CLOCK}<span>{esc(note[:1].upper() + note[1:])}</span></div>'
        if bits else ""
    )
    return card(head, body, foot)

def classified_line(category, subcategory):
    category, subcategory = label_or_none(category), label_or_none(subcategory)
    if not category:
        return ""
    return (
        f'<div style="display: flex; align-items: center; flex-wrap: wrap; gap: 10px; font-size: 14px; color: {TEXT_DIM}">'
        f'<span>Classified as</span>{category_pill(category, subcategory)}</div>'
    )

def suggestion_card(resolution, position, total):
    fix = parse_resolution(resolution)
    dots = "".join(
        f'<span style="flex: 1 1 0; height: 4px; border-radius: 2px; '
        f'background: {TEAL if k < position else "rgba(255,255,255,0.14)"}"></span>'
        for k in range(total)
    )
    head = (
        f'<div style="display: flex; align-items: center; justify-content: space-between; gap: 12px">'
        f'<span style="font-size: 12px; letter-spacing: 0.12em; text-transform: uppercase; white-space: nowrap; color: {TEAL}">'
        f'Suggested fix {position} of {total}</span>'
        f'<div style="display: flex; gap: 6px; flex: 0 1 {total * 28}px; min-width: 0" aria-hidden="true">{dots}</div></div>'
    )
    steps = "".join(f"<li>{md_inline(s)}</li>" for s in fix["steps"])
    steps_html = (
        f'<ol style="margin: 0; padding-left: 20px; display: flex; flex-direction: column; gap: 8px; '
        f'font-size: 14px; line-height: 1.55; color: {TEXT_SOFT}">{steps}</ol>'
        if steps else ""
    )
    body = (
        f'<div style="padding: 18px 20px; display: flex; flex-direction: column; gap: 12px">'
        f'<span style="{HEADING_FONT}; font-size: 18px; font-weight: 600; color: {TEXT_STRONG}">{md_inline(fix["title"])}</span>'
        f'{steps_html}</div>'
    )
    return card(head, body)

def resolved_card(number, category, subcategory, suggestion_no):
    path = " › ".join(v for v in map(label_or_none, (category, subcategory)) if v)
    ref = f"<span>Ticket {ticket_id(number)}</span>" if number else ""
    path_html = f"<span>{esc(path)}</span>" if path else ""
    body = (
        f'<div style="padding: 20px; display: flex; gap: 16px; align-items: flex-start">'
        f'<div style="flex: 0 0 44px; height: 44px; border-radius: 14px; display: flex; align-items: center; '
        f'justify-content: center; background: {TEAL}; color: {TEAL_INK}">{ICON_CHECK}</div>'
        f'<div style="display: flex; flex-direction: column; gap: 10px; min-width: 0">'
        f'<span style="{HEADING_FONT}; font-size: 18px; font-weight: 600; color: {TEXT_STRONG}">Your issue has been resolved</span>'
        f'<span style="font-size: 14px; line-height: 1.55; color: {TEXT_SOFT}">Suggested fix {int(suggestion_no)} did it. '
        f'We logged a resolved ticket, so keep this reference in case it comes back.</span>'
        f'<div style="display: flex; flex-wrap: wrap; gap: 8px 20px; font-size: 13px; color: {TEXT_DIM}">'
        f'{ref}{path_html}<span>State: Resolved</span></div></div></div>'
    )
    return card("", body, accent=True)

def assigned_card(data, category, subcategory, urgency, impact, severity):
    name = data.get("assigned_to_name") or "Support team"
    email = data.get("assigned_to_email")
    head = (
        f'<div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap">'
        f'<div style="display: flex; flex-direction: column; gap: 4px"><span style="font-size: 12px; color: {TEXT_MUTED}">'
        f'Your ticket ID</span>{ticket_id(data.get("number") or "Pending", size=20)}</div>'
        f'{state_pill(data.get("state") or "Pending")}</div>'
    )
    email_html = (
        f'<a href="mailto:{esc(email)}" style="font-size: 14px; color: {TEAL}; text-decoration: none">{esc(email)}</a>'
        if email else ""
    )
    path = " › ".join(v for v in map(label_or_none, (category, subcategory)) if v)
    tags = "".join(
        tag(t) for t in (
            path,
            f"Urgency: {urgency}" if urgency else "",
            f"Impact: {impact}" if impact else "",
            f"Severity: {severity}" if severity else "",
        ) if t
    )
    body = (
        f'<div style="padding: 18px 20px; display: flex; align-items: center; gap: 14px; flex-wrap: wrap">'
        f'<div aria-hidden="true" style="flex: 0 0 48px; height: 48px; border-radius: 50%; display: flex; align-items: center; '
        f'justify-content: center; {HEADING_FONT}; font-weight: 600; font-size: 16px; color: #E0E7FF; '
        f'background: rgba(129,140,248,0.22); border: 1px solid rgba(129,140,248,0.4)">{esc(initials(name))}</div>'
        f'<div style="display: flex; flex-direction: column; gap: 3px; flex: 1 1 200px; min-width: 0">'
        f'<span style="font-size: 12px; color: {TEXT_MUTED}">Assigned to</span>'
        f'<span style="{HEADING_FONT}; font-size: 17px; font-weight: 600; color: {TEXT_STRONG}">{esc(name)}</span>{email_html}</div></div>'
        f'<div style="display: flex; flex-wrap: wrap; gap: 8px; padding: 0 20px 18px">{tags}</div>'
    )
    return card(head, body, "Use this ticket ID to check its status anytime.")

def render_card(spec):
    """Rebuild a card stored in chat history. Unknown cards render as nothing."""
    if not spec:
        return ""
    kind, data = spec.get("type"), spec.get("data", {})
    if kind == "status":
        return status_card(data)
    if kind == "classified":
        return classified_line(data.get("category"), data.get("subcategory"))
    if kind == "suggestion":
        label = classified_line(data.get("category"), data.get("subcategory")) if data.get("show_class") else ""
        return label + suggestion_card(data.get("resolution"), data.get("position", 1), data.get("total", 1))
    if kind == "resolved":
        return resolved_card(data.get("number"), data.get("category"), data.get("subcategory"), data.get("suggestion_no", 1))
    if kind == "assigned":
        return assigned_card(
            data.get("ticket", {}), data.get("category"), data.get("subcategory"),
            data.get("urgency"), data.get("impact"), data.get("severity"),
        )
    return ""

####################### LAYOUT PIECES #######################

def welcome_hero(now=None):
    return (
        f'<div style="display: flex; flex-direction: column; gap: 10px; padding: 12px 0 6px">'
        f'<span style="{MONO_FONT}; font-size: 12px; color: {TEAL}; letter-spacing: 0.08em">{greeting(now).upper()}</span>'
        f'<p class="it-hero" style="margin: 0; {HEADING_FONT}; font-size: 34px; line-height: 1.2; font-weight: 500; letter-spacing: -0.02em; '
        f'color: {TEXT_STRONG}; max-width: 560px">Something not working? Let\'s get it sorted.</p></div>'
    )

def choice_tile(title, desc, icon):
    return (
        f'<div class="it-choice" style="display: flex; flex-direction: column; gap: 14px; padding: 22px; border-radius: 18px; '
        f'min-height: 150px; box-sizing: border-box; color: {TEXT}; {GLASS}">'
        f'<div style="width: 40px; height: 40px; border-radius: 12px; display: flex; align-items: center; justify-content: center; '
        f'background: rgba(94,234,212,0.12); color: {TEAL}">{icon}</div>'
        f'<div style="display: flex; flex-direction: column; gap: 6px"><span style="{HEADING_FONT}; font-size: 18px; '
        f'font-weight: 600; color: {TEXT_STRONG}">{esc(title)}</span>'
        f'<span style="font-size: 14px; line-height: 1.5; color: {TEXT_DIM}">{esc(desc)}</span></div></div>'
    )

def page_header(eyebrow, title, size=24):
    return (
        f'<div style="display: flex; flex-direction: column; gap: 4px">'
        f'<span style="font-size: 12px; letter-spacing: 0.12em; text-transform: uppercase; color: {TEXT_MUTED}">{esc(eyebrow)}</span>'
        f'<h1 style="margin: 0; padding: 0; {HEADING_FONT}; font-size: {size}px; font-weight: 600; letter-spacing: -0.015em; '
        f'color: {TEXT_STRONG}">{esc(title)}</h1></div>'
    )

def session_chip(session_id):
    return (
        f'<span style="display: inline-block; {MONO_FONT}; font-size: 12px; color: {TEXT_DIM}; padding: 7px 10px; '
        f'border-radius: 8px; {GLASS}">Session {esc(session_id)}</span>'
    )

def brand_block():
    return (
        f'<div style="display: flex; align-items: center; gap: 12px; padding: 4px 6px 18px">'
        f'<div style="width: 36px; height: 36px; border-radius: 11px; display: flex; align-items: center; justify-content: center; {GLASS}">{MARK}</div>'
        f'<div style="display: flex; flex-direction: column; gap: 2px"><span style="{HEADING_FONT}; font-size: 17px; font-weight: 600; '
        f'letter-spacing: -0.01em; color: #F1F4F9">IntelliTicket</span><span style="font-size: 12px; color: {TEXT_MUTED}">IT service desk</span></div></div>'
        f'<span style="display: block; font-size: 11px; letter-spacing: 0.12em; text-transform: uppercase; color: {TEXT_MUTED}; padding: 0 12px 6px">View</span>'
    )

def nav_item(icon, label, active):
    look = (
        "background: rgba(94,234,212,0.10); color: #E6FFFA; border: 1px solid rgba(94,234,212,0.22)" if active
        else f"color: {TEXT_DIM}; border: 1px solid transparent"
    )
    return (
        f'<div class="it-nav" style="display: flex; align-items: center; gap: 12px; padding: 11px 12px; border-radius: 12px; '
        f'font-size: 14px; font-weight: 500; min-height: 44px; box-sizing: border-box; {look}">{icon}<span>{esc(label)}</span></div>'
    )

def service_card(online):
    dot, label, note = (
        (TEAL, "Classifier ready", "New issues are categorised and routed to the help desk by priority.") if online
        else (ORANGE, "Service offline", "The ticketing API isn't answering. Start the backend on port 8000.")
    )
    return (
        f'<div style="margin-top: 28px; border-radius: 14px; padding: 14px; display: flex; flex-direction: column; gap: 8px; {GLASS}">'
        f'<div style="display: flex; align-items: center; gap: 8px"><span aria-hidden="true" style="width: 8px; height: 8px; '
        f'border-radius: 50%; background: {dot}; box-shadow: 0 0 0 4px {dot}26"></span>'
        f'<span style="font-size: 13px; font-weight: 500; color: {TEXT}">{label}</span></div>'
        f'<span style="font-size: 12px; line-height: 1.45; color: {TEXT_MUTED}">{note}</span></div>'
    )

####################### GLOBAL CSS #######################

def overlay_button_css(key):
    """Make the button in a keyed container cover it, so the whole tile is clickable.

    Streamlit wraps each widget in its own `position: relative` element, which carries the
    widget's key. That wrapper has to fill the tile; positioning .stButton alone only fills the wrapper.
    """
    return (
        f".st-key-{key} {{ position: relative; }}"
        f".st-key-{key} .st-key-{key}_btn {{ position: absolute !important; inset: 0; width: auto !important; height: auto !important; margin: 0; z-index: 2; }}"
        f".st-key-{key}_btn .stButton, .st-key-{key}_btn .stButton button {{ width: 100% !important; height: 100%; }}"
        f".st-key-{key}_btn .stButton button {{ opacity: 0; cursor: pointer; }}"
        f".st-key-{key}:hover .it-choice {{ border-color: rgba(94,234,212,0.5) !important; background: rgba(94,234,212,0.06) !important; }}"
        f".st-key-{key}:hover .it-nav {{ background: rgba(255,255,255,0.05); }}"
        f".st-key-{key}:has(button:focus-visible) :is(.it-choice, .it-nav) {{ outline: 2px solid {TEAL}; outline-offset: 3px; }}"
    )

BASE_CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500&family=Space+Grotesk:wght@500;600&display=swap');
html, body, .stApp, .stApp [data-testid="stMarkdownContainer"] {{ font-family: 'Inter', system-ui, sans-serif; }}
/* Streamlit pulls every markdown block up 1rem to hide a trailing paragraph margin. Our HTML has none, so blocks would touch. */
.stApp .stMarkdown [data-testid="stMarkdownContainer"] {{ margin-bottom: 0; }}
.stApp .stMarkdown [data-testid="stMarkdownContainer"] > p:last-child {{ margin-bottom: 0; }}
/* This stylesheet's own element should not take up a row. */
.stApp [data-testid="stElementContainer"]:has(style) {{ display: none; }}
/* The bar with the input box has the page's background too, so that messages disappear behind it. */
.stApp, .stApp [data-testid="stBottom"] {{
    background-color: #090C12;
    background-image:
        radial-gradient(circle at calc(100% - 160px) -60px, rgba(94,234,212,0.11), rgba(94,234,212,0) 420px),
        radial-gradient(circle at 420px calc(100% + 40px), rgba(129,140,248,0.09), rgba(129,140,248,0) 340px),
        radial-gradient(rgba(255,255,255,0.055) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 22px 22px;
    background-attachment: fixed;
    color: {TEXT};
}}
header[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stHeaderActionElements"] {{ display: none; }}
[data-testid="stBottom"] {{ -webkit-mask-image: linear-gradient(transparent, #000 16px); mask-image: linear-gradient(transparent, #000 16px); }}
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {{ background: transparent; }}
h1, h2, h3, h4, p, span, label, li {{ color: inherit; }}
a {{ color: {TEAL}; }}

[data-testid="stSidebar"] {{
    background: rgba(13,17,26,0.78);
    border-right: 1px solid rgba(255,255,255,0.07);
    backdrop-filter: blur(22px);
}}
[data-testid="stSidebar"] * {{ color: inherit; }}

.stButton > button {{
    min-height: 44px; padding: 0 18px; border-radius: 12px;
    font-family: 'Inter', sans-serif; font-size: 14px; font-weight: 500;
    color: {TEXT}; {GLASS};
    transition: background 0.15s ease, border-color 0.15s ease;
}}
.stButton > button:hover {{ background: rgba(255,255,255,0.09); border-color: rgba(94,234,212,0.4); color: {TEXT_STRONG}; }}
.stButton > button:focus-visible {{ outline: 2px solid {TEAL}; outline-offset: 2px; }}
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"] {{
    background: {TEAL}; border-color: {TEAL}; color: {TEAL_INK}; font-weight: 600;
}}
.stButton > button[kind="primary"] p, .stButton > button[data-testid="stBaseButton-primary"] p {{ color: {TEAL_INK}; }}
.stButton > button[kind="primary"]:hover {{ background: #99F6E4; border-color: #99F6E4; }}
.stButton > button:disabled {{ opacity: 0.45; }}

[data-testid="stChatInput"] {{ max-width: 700px; margin: 0 auto; }}
[data-testid="stChatInput"] > div {{
    border-radius: 16px; background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1); backdrop-filter: blur(18px);
}}
[data-testid="stChatInput"] [data-baseweb] {{ background: transparent; }}  /* Streamlit 1.50 paints these opaque */
[data-testid="stChatInput"] textarea {{ color: {TEXT}; font-family: 'Inter', system-ui, sans-serif; font-size: 15px; }}
[data-testid="stChatInput"] button {{ background: {TEAL}; color: {TEAL_INK}; border-radius: 12px; }}
[data-testid="stChatInput"]:has(textarea:focus) > div {{ border-color: rgba(94,234,212,0.45); box-shadow: 0 0 0 4px rgba(94,234,212,0.10); }}
[data-testid="stChatInput"]:has(textarea:disabled) {{ opacity: 0.55; }}

[class*="st-key-chat_actions"], .st-key-triage_card {{ margin-left: 44px; width: calc(100% - 44px) !important; }}
.st-key-chat_header > :first-child, .st-key-triage_submit > :first-child {{ margin-right: auto; }}
.st-key-triage_card {{ border-radius: 18px; padding: 20px; box-sizing: border-box; gap: 20px; {GLASS}; }}
[class*="st-key-triage_"]:not(.st-key-triage_card) {{ gap: 8px; }}
.st-key-triage_submit {{ border-top: {DIVIDER}; padding-top: 16px; }}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {{ gap: 6px; }}
.stButton > button p {{ white-space: nowrap; }}
.st-key-chat_actions_welcome [data-testid="stColumn"] :has(.it-choice), .st-key-chat_actions_welcome .it-choice {{ height: 100%; }}
/* Once the sidebar collapses, its menu button sits over the page: give it a bar to sit on. */
@media (max-width: 900px) {{
    header[data-testid="stHeader"] {{ background: rgba(9,12,18,0.82); backdrop-filter: blur(14px); }}
    .stApp .block-container {{ padding-top: 4.5rem; }}
}}
@media (max-width: 640px) {{
    [class*="st-key-chat_actions"], .st-key-triage_card {{ margin-left: 0; width: 100% !important; }}
    .it-hero {{ font-size: 28px !important; }}
    /* Title and button share one line: drop the session chip and tighten both. */
    .st-key-chat_header {{ flex-wrap: nowrap !important; }}
    .st-key-chat_header > :nth-child(2) {{ display: none; }}
    .st-key-chat_header h1 {{ font-size: 18px !important; }}
    .st-key-chat_header .stButton > button {{ padding-left: 10px; padding-right: 10px; }}
    .st-key-chat_header .stButton > button p {{ font-size: 13px; }}
    .it-choice {{ flex-direction: row !important; min-height: 0 !important; padding: 16px !important; }}
    .it-choice > :first-child {{ flex: 0 0 40px; }}
}}
{overlay_button_css("choice_status")}
{overlay_button_css("choice_submit")}
{overlay_button_css("nav_chat")}
{overlay_button_css("nav_dash")}
"""

CHAT_CSS = """.block-container { max-width: 860px; padding-top: 2.2rem; }
/* Keep the end of the conversation in view while it grows. Streamlit scrolls down as well, but sometimes stops doing it. */
[data-testid="stMainBlockContainer"] { overflow-anchor: none; }
[data-testid="stMainBlockContainer"] + div { min-height: 1px; overflow-anchor: auto; }"""
DASHBOARD_CSS = """.block-container { max-width: 1320px; padding-top: 2.2rem; }
/* In a narrow panel, bars drop below their labels instead of being squeezed out. */
.it-panel { container-type: inline-size; }
@container (max-width: 620px) {
    .it-bar-wide { grid-template-columns: minmax(0, 1fr) auto !important; row-gap: 6px !important; }
    .it-bar-wide > :nth-child(2) { grid-row: 2; grid-column: 1 / -1; }
}
@container (max-width: 400px) {
    .it-bar-sla { grid-template-columns: minmax(0, 1fr) auto !important; row-gap: 6px !important; }
    .it-bar-sla > :nth-child(2) { grid-row: 2; grid-column: 1 / -1; }
}"""
