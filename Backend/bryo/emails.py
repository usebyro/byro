import re
from decimal import Decimal
"""
Transactional email templates for Byro.
Each function returns a dict: { subject, html, text }

Shared visual system: one 560px card, one type scale, and Byro's actual
brand color (#4F6EF7 — the same indigo used for primary buttons and the
active nav state across the app) for every status badge and primary
button, instead of a color that varies per template.
"""

INK = "#14161C"
BODY = "#3B4252"
MUTED = "#5B6272"
BORDER = "#E3E8F0"
SURFACE = "#F7F9FC"
PAGE_BG = "#F3F6FB"
HAIRLINE = "#EDF0F5"

BRAND = "#3669F6"
BRAND_DARK = "#2451D6"
BRAND_BG = "#EEF3FF"

NEUTRAL = BRAND_DARK
NEUTRAL_BG = BRAND_BG
TIME = BRAND_DARK
TIME_BG = "#FFF4CC"
GROWTH = BRAND_DARK
GROWTH_BG = BRAND_BG
MONEY = BRAND_DARK
MONEY_BG = "#E3F5EC"

# Badge text colours that are readable on their own tinted backgrounds.
_BADGE_INK = {TIME_BG: "#6B4A08", MONEY_BG: "#1F6B47"}

FONT_STACK = "'Nunito Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
DISPLAY_STACK = "'Bricolage Grotesque','Nunito Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif"


def _badge(label, color, bg):
    color = _BADGE_INK.get(bg, color)
    return f"""<table cellpadding="0" cellspacing="0" style="margin:0 0 20px;">
      <tr>
        <td style="background:{bg};border-radius:999px;padding:6px 12px;">
          <span style="color:{color};font-size:12px;font-weight:800;letter-spacing:0.08em;text-transform:uppercase;">{label}</span>
        </td>
      </tr>
    </table>"""


def _button(url, label, color):
    return f"""<a href="{url}" style="display:block;background:{BRAND};color:#ffffff;text-decoration:none;font-size:16px;font-weight:700;padding:15px 26px;border-radius:999px;text-align:center;">{label}</a>"""


def _text_link(url, label):
    return f"""<p style="text-align:center;margin:12px 0 0;">
      <a href="{url}" style="display:block;border:1px solid #D5DBE5;color:{INK};font-size:15px;font-weight:700;text-decoration:none;padding:14px 22px;border-radius:999px;">{label}</a>
    </p>"""


def _cell(label, value, mono=False, colspan=None):
    font = "font-family:'Courier New',Courier,monospace;letter-spacing:0.02em;" if mono else ""
    span = f' colspan="{colspan}"' if colspan else ""
    width = "" if colspan else "width:50%;"
    return f"""<td{span} style="{width}padding:10px 18px;border-bottom:1px solid {HAIRLINE};vertical-align:top;">
      <p style="color:{MUTED};font-size:13px;margin:0 0 3px;">{label}</p>
      <p style="color:{INK};font-size:15px;font-weight:700;margin:0;{font}">{value}</p>
    </td>"""


def _logo_url():
    from django.conf import settings
    return f"{getattr(settings, 'SITE_URL', 'https://usebyro.com').rstrip('/')}/assets/images/logo-email.png"


def _shell(badge_html, headline, body_html, footer_text, preheader=""):
    pre = (
        f'<div style="display:none;max-height:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;color:{PAGE_BG};">{preheader}</div>'
        if preheader else ""
    )
    heading = (
        f'<h1 class="h1" style="margin:0 0 20px;font-family:{DISPLAY_STACK};font-size:32px;word-wrap:break-word;font-weight:700;color:{INK};line-height:1.1;letter-spacing:-0.02em;">{headline}</h1>'
        if headline else ""
    )
    footer_html = (
        f'<p style="color:{MUTED};font-size:12px;line-height:1.6;margin:0 0 6px;">{footer_text}</p>'
        if footer_text else ""
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="x-apple-disable-message-reformatting">
<style>
  body {{ margin:0; padding:0; -webkit-text-size-adjust:100%; }}
  img {{ max-width:100%; height:auto; }}
  @media only screen and (max-width:480px) {{
    .outer {{ padding:12px 10px 24px !important; }}
    .pad {{ padding:24px 20px !important; }}
    .bar {{ padding:0 20px !important; }}
    .h1 {{ font-size:26px !important; }}
    .btn {{ display:block !important; width:100% !important; margin:0 0 10px !important; }}
    .tile {{ display:block !important; width:100% !important; margin:0 0 10px !important; }}
  }}
</style>
</head>
<body style="margin:0;padding:0;background-color:{PAGE_BG};">
<div class="outer" style="background-color:{PAGE_BG};padding:24px 24px 32px;font-family:{FONT_STACK};color:{INK};">
  {pre}
  <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:600px;margin:0 auto;width:100%;">
    <tr>
      <td style="background:#ffffff;border-radius:24px;overflow:hidden;">
        <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="width:100%;">
          <tr>
            <td class="bar" style="height:72px;padding:0 32px;border-bottom:1px solid {HAIRLINE};">
              <img src="{_logo_url()}" alt="Byro" width="54" height="26" style="display:block;height:26px;width:54px;border:0;">
            </td>
          </tr>
          <tr>
            <td class="pad" style="padding:32px;">
              {badge_html}
              {heading}
              {body_html}
            </td>
          </tr>
        </table>
      </td>
    </tr>
    <tr>
      <td style="text-align:center;padding:16px 8px 0;">
        {footer_html}
        <p style="color:{MUTED};font-size:12px;line-height:1.6;margin:0;">Questions? Reply to this email or write to <a href="mailto:support@usebyro.com" style="color:{BRAND_DARK};font-weight:700;text-decoration:none;">support@usebyro.com</a></p>
      </td>
    </tr>
  </table>
</div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Building blocks. Each one matches a piece of the email designs, using tables
# and inline styles because mail clients ignore flexbox, grid and most CSS.
# ---------------------------------------------------------------------------

def format_event_date(day):
    """'Sun, 11 Oct 2026'."""
    return f"{day:%a}, {day.day} {day:%b %Y}" if day else ""


def format_event_time(t, tz=""):
    """'9:00 AM WAT' (the zone is only named for Lagos events)."""
    if not t:
        return ""
    text = f"{t.hour % 12 or 12}:{t:%M} {'AM' if t.hour < 12 else 'PM'}"
    return f"{text} WAT" if "lagos" in (tz or "").lower() else text


def _money(amount):
    value = Decimal(str(amount))
    return f"₦{value:,.0f}" if value == value.to_integral_value() else f"₦{value:,.2f}"


def _first(name):
    return (name or "").strip().split(" ")[0] or "there"


def _h(text):
    from html import escape
    return escape(str(text or ""))


def _btn(url, label, primary=True):
    look = (
        f"background:{BRAND};color:#ffffff;font-size:16px;padding:15px 26px;"
        if primary else
        f"border:1px solid #D5DBE5;color:{INK};font-size:15px;padding:14px 22px;"
    )
    # Padding, not a fixed height: one line is 50px tall, and a label that wraps (large text, narrow
    # phones) makes the button taller instead of spilling out of it.
    return (
        f'<a class="btn" href="{url}" style="display:inline-block;{look}line-height:20px;'
        f'box-sizing:border-box;max-width:100%;margin:0 10px 10px 0;'
        f'text-decoration:none;font-weight:700;border-radius:26px;text-align:center;">{label}</a>'
    )


def _btn_row(*buttons):
    """Buttons sit side by side when there is room and stack when there is not."""
    return f'<div style="margin:0 0 10px;font-size:0;">{"".join(buttons)}</div>'


def _lead(html):
    return f'<p style="margin:0 0 20px;font-size:16px;line-height:1.6;color:{BODY};">{html}</p>'


def _small(html):
    return f'<p style="margin:0 0 20px;font-size:14px;line-height:1.6;color:{MUTED};">{html}</p>'


def _rows(rows):
    """A bordered box of label / value lines, like the details panel in the designs."""
    last = len(rows) - 1
    body = "".join(
        f'<tr><td style="padding:10px 0;{"" if n == last else f"border-bottom:1px solid {HAIRLINE};"}font-size:15px;color:{MUTED};vertical-align:top;">{label}</td>'
        f'<td style="padding:10px 0 10px 16px;{"" if n == last else f"border-bottom:1px solid {HAIRLINE};"}font-size:15px;font-weight:700;color:{INK};text-align:right;vertical-align:top;word-break:break-word;">{value}</td></tr>'
        for n, (label, value) in enumerate(rows)
    )
    return (
        f'<table cellpadding="0" cellspacing="0" style="width:100%;border:1px solid {BORDER};border-radius:18px;border-collapse:separate;margin:0 0 20px;">'
        f'<tr><td style="padding:6px 18px;"><table cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse;">{body}</table></td></tr></table>'
    )


def _callout(title, bullets):
    items = "".join(f'<div style="padding-top:8px;font-size:15px;color:{INK};">&bull; {b}</div>' for b in bullets)
    return (
        f'<table cellpadding="0" cellspacing="0" style="width:100%;margin:0 0 20px;"><tr>'
        f'<td style="background:{SURFACE};border-radius:18px;padding:16px 18px;">'
        f'<div style="font-size:15px;font-weight:700;color:{INK};">{title}</div>{items}</td></tr></table>'
    )


def _tiles(tiles):
    cells = "".join(
        f'<div class="tile" style="display:inline-block;vertical-align:top;box-sizing:border-box;width:31%;min-width:120px;margin:0 8px 10px 0;'
        f'border:1px solid {BORDER};border-radius:16px;padding:14px 16px;">'
        f'<div style="font-family:{DISPLAY_STACK};font-size:26px;font-weight:700;color:{INK};line-height:1.2;">{value}</div>'
        f'<div style="font-size:13px;font-weight:700;color:{MUTED};padding-top:2px;">{label}</div></div>'
        for value, label in tiles
    )
    return f'<div style="margin:0 0 10px;font-size:0;">{cells}</div>'


def _timeline(steps):
    """steps: [(title, subtitle, done)]"""
    rows = ""
    for title, sub, done in steps:
        dot = (
            f'<div style="width:24px;height:24px;line-height:24px;border-radius:12px;background:{INK};color:#ffffff;font-size:13px;font-weight:800;text-align:center;">&#10003;</div>'
            if done else
            '<div style="width:20px;height:20px;border-radius:12px;border:2px solid #C9D0DC;background:#ffffff;"></div>'
        )
        rows += (
            f'<tr><td width="36" style="padding:0 12px 14px 0;vertical-align:top;">{dot}</td>'
            f'<td style="padding:0 0 14px;vertical-align:top;"><div style="font-size:15px;font-weight:800;color:{INK if done else MUTED};">{title}</div>'
            f'<div style="font-size:13px;color:{MUTED};padding-top:2px;">{sub}</div></td></tr>'
        )
    return f'<table cellpadding="0" cellspacing="0" style="width:100%;margin:0 0 6px;">{rows}</table>'


def _maps_link(location):
    from urllib.parse import quote
    return f"https://www.google.com/maps/search/?api=1&query={quote(location)}"


def _join_link(url):
    """An online event's joining link, clickable and written out in full."""
    return f'<a href="{_h(url)}" style="color:{BRAND_DARK};text-decoration:underline;word-break:break-all;">{_h(url)}</a>'


def _api_public_url():
    from django.conf import settings
    return getattr(settings, "API_PUBLIC_URL", "https://byro-production.up.railway.app").rstrip("/")


# ---------------------------------------------------------------------------
# The eight emails
# ---------------------------------------------------------------------------

def ticket_confirmation_email(name, event_name, date, time, location, ticket_id, form_answers=None, ticket_url=None,
                              tier_label=None, holder_name=None, bought_by=None, qr_url=None, calendar_url=None,
                              shared_order=False, virtual_link=None):
    """
    "You're going to {event}": one email per ticket, with the ticket image attached.

    `date`/`time` are display strings. `tier_label` is e.g. "General admission x 1".
    `bought_by` is set when someone else bought the ticket for this person.
    `shared_order` is true when the order holds other tickets, which go to their own holders.
    """
    view_url = ticket_url or "https://usebyro.com"
    cal = calendar_url or (f"{_api_public_url()}/api/tickets/{ticket_id}/calendar/" if ticket_id else "")
    when = " · ".join(x for x in [date, time] if x)

    rows = [("Event", _h(event_name)), ("Date", _h(when))]
    if location:
        rows.append(("Venue", _h(location)))
    if virtual_link:
        rows.append(("Join link", _join_link(virtual_link)))
    if tier_label:
        rows.append(("Ticket", _h(tier_label)))
    rows.append(("Name", _h(holder_name or name)))

    answers_html = ""
    answers_text = ""
    if form_answers:
        pairs = [(a.get("question", ""), a.get("answer", "")) for a in form_answers if a.get("question") and a.get("answer")]
        if pairs:
            answers_html = _rows([(_h(q), _h(a)) for q, a in pairs])
            answers_text = "".join(f"{q}: {a}\n" for q, a in pairs) + "\n"

    buttons = [_btn(view_url, "View ticket")]
    if cal:
        buttons.append(_btn(cal, "Add to calendar", primary=False))
    note_html = " Everyone in the same order gets their own email." if shared_order else ""
    note_text = " Everyone in the same order gets their own email." if shared_order else ""
    gifted = _small(f"Ticket bought for you by {_h(bought_by)}.") if bought_by else ""

    body_html = (
        _lead(f"Here&#8217;s your ticket for <b>{_h(event_name)}</b>. It&#8217;s just for you.{note_html}")
        + _rows(rows) + answers_html
        + _small("Your ticket is attached to this email. Show it at entry.")
        + _btn_row(*buttons)
        + gifted
    )
    html = _shell(
        _badge("Your ticket", NEUTRAL, NEUTRAL_BG),
        f"You&#8217;re going, {_h(_first(holder_name or name))}",
        body_html,
        f"You&#8217;re getting this because a ticket for {_h(event_name)} was issued in your name.",
        preheader="Your ticket is attached.",
    )
    text = (
        f"You're going, {_first(holder_name or name)}\n\n"
        f"Here's your ticket for {event_name}. It's just for you.{note_text}\n\n"
        f"Event: {event_name}\nDate: {when}\n" + (f"Venue: {location}\n" if location else "")
        + (f"Join link: {virtual_link}\n" if virtual_link else "")
        + (f"Ticket: {tier_label}\n" if tier_label else "") + f"Name: {holder_name or name}\n\n"
        + answers_text
        + "Your ticket is attached to this email. Show it at entry.\n\n"
        + f"View ticket: {view_url}\n" + (f"Add to calendar: {cal}\n" if cal else "")
        + (f"\nTicket bought for you by {bought_by}.\n" if bought_by else "")
        + "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"You're going to {event_name}", "html": html, "text": text}


def event_reminder_email(name, event_name, date, time, location, ticket_url=None, virtual_link=None, tier_label=None):
    """Attendee reminder, sent the day before."""
    view_url = ticket_url or "https://usebyro.com"
    when = " · ".join(x for x in [date, time] if x)

    rows = [("When", _h(when))]
    if location:
        rows.append(("Where", f'{_h(location)} · <a href="{_maps_link(location)}" style="color:{BRAND_DARK};text-decoration:none;">Get directions</a>'))
    if virtual_link:
        rows.append(("Join link", _join_link(virtual_link)))
    if tier_label:
        rows.append(("Your ticket", _h(tier_label)))

    body_html = (
        _lead("Quick details so you can plan your day.")
        + _rows(rows)
        + _btn_row(_btn(view_url, "Show my ticket"))
    )
    short = " · ".join(x for x in [date, time] if x)
    html = _shell(
        _badge("Tomorrow", TIME, TIME_BG),
        "",  # the subject line already says this
        body_html,
        f"You&#8217;re getting this because you have a ticket for {_h(event_name)}.",
        preheader=f"{short}{' at ' + _h(location) if location else ''}. Your ticket is inside.",
    )
    text = (
        f"See you tomorrow at {event_name}\n\nQuick details so you can plan your day.\n\n"
        f"When: {when}\n" + (f"Where: {location} ({_maps_link(location)})\n" if location else "")
        + (f"Join link: {virtual_link}\n" if virtual_link else "") + (f"Your ticket: {tier_label}\n" if tier_label else "")
        + "\n"
        f"Show my ticket: {view_url}\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{event_name} is tomorrow", "html": html, "text": text}


def organizer_event_reminder_email(name, event_name, date, time, tickets_sold, dashboard_url=None,
                                   location="", capacity=None, revenue=None, checkin_url=None):
    """Organiser reminder, sent the day before: how sales stand and a check-in plan."""
    manage_url = dashboard_url or "https://usebyro.com"
    checkin = checkin_url or manage_url
    where = f" · {_h(location)}" if location else ""
    when = " · ".join(x for x in [date, time] if x)
    sold_word = "ticket" if tickets_sold == 1 else "tickets"

    tiles = [(str(tickets_sold), f"{sold_word} sold"), ("No cap" if not capacity else str(capacity), "capacity")]
    if revenue is not None:
        tiles.append((_money(revenue), "revenue"))

    body_html = (
        _lead(f"<b>{_h(event_name)}</b> · {_h(when)}{where}")
        + _tiles(tiles)
        + _callout("Get ready", [
            "Open the check-in scanner on your phone and test it once",
            "Add co-hosts who will help at the door",
            "Share the link one more time for last-minute sales",
        ])
        + _btn_row(_btn(checkin, "Open check-in"), _btn(manage_url, "Manage event", primary=False))
    )
    html = _shell(
        _badge("For organisers", NEUTRAL, NEUTRAL_BG),
        "",  # the subject line already says this
        body_html,
        f"You&#8217;re getting this because you host {_h(event_name)} on Byro.",
        preheader=f"{tickets_sold} {sold_word} sold so far. Here is your check-in plan.",
    )
    text = (
        f"Your event starts tomorrow\n\n{event_name} · {when}{' · ' + location if location else ''}\n\n"
        + "".join(f"{label}: {value}\n" for value, label in tiles)
        + "\nGet ready:\n- Open the check-in scanner on your phone and test it once\n- Add co-hosts who will help at the door\n"
        "- Share the link one more time for last-minute sales\n\n"
        f"Open check-in: {checkin}\nManage event: {manage_url}\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{event_name} starts tomorrow", "html": html, "text": text}


def sale_email(buyer, event_name, tier_lines, quantity, sold, capacity, event_url, free=False, total=None):
    """To an organiser or co-host the moment an order completes. total is what the order's tickets sold for: the
    price the organiser set, less any promo discount. It never includes a Byro fee and is not the buyer's charge.
    Co-hosts get no money line. Kept short on purpose: who, what, how much, how many left."""
    noun = "ticket" if quantity == 1 else "tickets"
    word = "claimed" if free else "sold"
    sold_out = bool(capacity) and sold >= capacity
    headline = f"{buyer} claimed {quantity} free {noun}" if free else f"{buyer} bought {quantity} {noun}"
    rows = [("Tickets", "<br>".join(f"{_h(n)} &times; {q}" for n, q in tier_lines))]
    if not free and total is not None:
        rows.append(("Total", _money(total)))
    if sold_out:
        status = (
            f'<p style="margin:0 0 20px;"><span style="display:inline-block;padding:7px 13px;border-radius:999px;background:{MONEY_BG};'
            f'color:#1F6B47;font-size:13px;font-weight:800;letter-spacing:0.06em;">SOLD OUT</span></p>'
        )
        count = "Sold out"
    else:
        count = f"{sold} of {capacity} {word}" if capacity else f"{sold} {word}"
        status = f'<p style="margin:0 0 20px;font-size:16px;color:{INK};">{count}</p>'
    body_html = (
        f'<p style="margin:0 0 20px;font-family:{DISPLAY_STACK};font-size:18px;font-weight:700;color:{INK};">{_h(event_name)}</p>'
        + _rows(rows) + status + _btn_row(_btn(event_url, "View attendees"))
    )
    html = _shell(
        _badge("New claim" if free else "New sale", NEUTRAL, NEUTRAL_BG),
        _h(headline),
        body_html,
        "",
        preheader=(("Free" if free else _money(total)) + " &middot; " + count) if (free or total is not None) else count,
    )
    lines = "".join(f"{n} x {q}\n" for n, q in tier_lines)
    text = (
        f"{headline}\n{event_name}\n\n{lines}"
        + (f"Total: {_money(total)}\n" if (not free and total is not None) else "")
        + f"{count}\n\nView attendees: {event_url}\n\nByro Team\nsupport@usebyro.com"
    )
    subject = f"{buyer} claimed {quantity} free {noun} for {event_name}" if free else f"{buyer} bought {quantity} {noun} for {event_name}"
    return {"subject": subject, "html": html, "text": text}


def sales_summary_email(tickets, orders, sold_word, day_label, sections, more, preheader, sales_url, when="yesterday", on="on"):
    """The 8 AM summary of yesterday's sales. sections: [{event_name, rows: [(buyer, tiers, amount or None)],
    total: money text or None}]; more is how many orders did not fit."""
    noun = "ticket" if tickets == 1 else "tickets"
    order_word = "order" if orders == 1 else "orders"
    headline = f"{tickets} {noun} {sold_word} {when}"
    parts = [f'<p style="margin:0 0 20px;font-size:16px;color:{MUTED};">{orders} {order_word} {on} {_h(day_label)}.</p>']
    for sec in sections:
        rows = "".join(
            f'<tr><td style="padding:12px 12px 12px 0;border-top:1px solid {HAIRLINE};font-size:16px;font-weight:700;color:{INK};">{_h(b)}'
            f'<div style="font-size:14px;font-weight:600;color:{MUTED};">{_h(t)}</div></td>'
            f'<td style="white-space:nowrap;padding:12px 0;border-top:1px solid {HAIRLINE};font-size:16px;font-weight:800;color:{INK};text-align:right;vertical-align:top;">{a or ""}</td></tr>'
            for b, t, a in sec["rows"]
        )
        total = (
            f'<tr><td style="padding:12px 12px 12px 0;border-top:1px solid #D5DBE5;font-size:16px;color:{MUTED};">Total</td>'
            f'<td style="white-space:nowrap;padding:12px 0;border-top:1px solid #D5DBE5;font-size:16px;font-weight:800;color:{INK};text-align:right;">{sec["total"]}</td></tr>'
        ) if sec["total"] else ""
        parts.append(
            f'<p style="margin:0 0 4px;font-family:{DISPLAY_STACK};font-size:18px;font-weight:700;color:{INK};">{_h(sec["event_name"])}</p>'
            f'<table cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse;margin:0 0 20px;">{rows}{total}</table>'
        )
    if more:
        parts.append(f'<p style="margin:0 0 20px;font-size:15px;color:{MUTED};">+ {more} more {"order" if more == 1 else "orders"}</p>')
    parts.append(_btn_row(_btn(sales_url, "View sales")))
    html = _shell(
        _badge("Daily sales", NEUTRAL, NEUTRAL_BG),
        _h(headline),
        "".join(parts),
        "",
        preheader=preheader,
    )
    lines = []
    for sec in sections:
        lines.append(sec["event_name"])
        lines += [f"- {b}: {t}" + (f" - {a}" if a else "") for b, t, a in sec["rows"]]
        if sec["total"]:
            lines.append(f"Total: {sec['total']}")
        lines.append("")
    text = (
        f"{headline}\n{orders} {order_word} {on} {day_label}.\n\n" + "\n".join(lines)
        + (f"+ {more} more {'order' if more == 1 else 'orders'}\n\n" if more else "")
        + f"View sales: {sales_url}\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": headline, "html": html, "text": text}


def data_export_email(name, download_url):
    """Their data is ready: a link that works for 7 days and only for them, once signed in."""
    first = (name or "").strip().split(" ")[0] or "there"
    body_html = (
        _lead(f"Hi {_h(first)}, your data is ready. It has your events, guest lists and sales as CSV files in one zip.")
        + _btn_row(_btn(download_url, "Download my data"))
        + _small("The link works for 7 days and only when you are signed in to Byro. "
                 "If you didn&#8217;t ask for this, ignore this email and nothing is shared.")
    )
    html = _shell(
        _badge("Your data", TIME, TIME_BG),
        "Your data is ready",
        body_html,
        "You&#8217;re getting this because a data download was requested from your Byro settings.",
        preheader="Download your events, guest lists and sales as CSV files.",
    )
    text = (
        f"Your data is ready\n\nHi {first}, your data is ready. It has your events, guest lists and sales as CSV files in one zip.\n\n"
        f"Download my data: {download_url}\n\n"
        "The link works for 7 days and only when you are signed in to Byro. "
        "If you didn't ask for this, ignore this email and nothing is shared.\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": "Your Byro data is ready", "html": html, "text": text}


def abandoned_checkout_email(name, event_name, date, time, location, tier_label, event_url, quantity=1):
    """Sent once to someone who started checkout and never finished paying."""
    first = (name or "").strip().split(" ")[0] or "there"
    when = " · ".join(x for x in [date, time] if x)
    rows = [("When", _h(when))]
    if location:
        rows.append(("Where", _h(location)))
    if tier_label:
        rows.append(("Tickets", _h(f"{tier_label} × {quantity}" if quantity and quantity > 1 else tier_label)))
    body_html = (
        _lead(f"Hi {_h(first)}, you chose tickets for <b>{_h(event_name)}</b> but didn&#8217;t finish checking out. "
              "Tickets aren&#8217;t reserved until you pay, so they can sell out.")
        + _rows(rows)
        + _btn_row(_btn(event_url, "Finish my order"))
        + _small("Already paid? If money left your account and you didn&#8217;t get a ticket email, "
                 "reply to this email and we&#8217;ll sort it out.")
    )
    html = _shell(
        _badge("Unfinished order", TIME, TIME_BG),
        "Your tickets aren&#8217;t booked yet",
        body_html,
        f"You&#8217;re getting this one reminder because you started checkout for {_h(event_name)}. "
        f'<a href="{_settings_url()}" style="color:{BRAND_DARK};">Manage Byro emails</a>',
        preheader=f"You didn&#8217;t finish your order for {_h(event_name)}. Tickets aren&#8217;t reserved until you pay.",
    )
    text = (
        f"Your tickets for {event_name} aren't booked yet\n\n"
        f"Hi {first}, you chose tickets for {event_name} but didn't finish checking out. "
        "Tickets aren't reserved until you pay, so they can sell out.\n\n"
        f"When: {when}\n" + (f"Where: {location}\n" if location else "")
        + (f"Tickets: {tier_label}{f' x {quantity}' if quantity and quantity > 1 else ''}\n" if tier_label else "")
        + f"\nFinish my order: {event_url}\n\n"
        "Already paid? If money left your account and you didn't get a ticket email, reply to this email and we'll sort it out.\n\n"
        f"Manage Byro emails: {_settings_url()}\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"Still want to go to {event_name}?", "html": html, "text": text}


def _settings_url():
    from django.conf import settings
    return f"{(getattr(settings, 'FRONTEND_URL', '') or 'https://usebyro.com').rstrip('/')}/dashboard/settings"


def _next_milestone(n):
    for step in (1, 10, 25, 50, 100):
        if n < step:
            return step
    return (n // 100 + 1) * 100


def milestone_reached_email(name, event_name, milestone, tickets_sold, dashboard_url=None, share_url=None):
    """Organiser milestone: the 1st sale, then 10, 25, 50, 100 and every 100 after."""
    dash = dashboard_url or "https://usebyro.com"
    share = share_url or dash
    word = "ticket" if milestone == 1 else "tickets"
    nxt = _next_milestone(milestone)
    banner = (
        f'<table cellpadding="0" cellspacing="0" style="width:100%;margin:0 0 20px;"><tr><td style="background:{BRAND};border-radius:20px;padding:28px;color:#ffffff;">'
        f'<div style="font-size:13px;font-weight:800;letter-spacing:0.1em;opacity:0.85;">MILESTONE</div>'
        f'<div style="font-family:{DISPLAY_STACK};font-size:64px;font-weight:700;line-height:1.05;">{milestone}</div>'
        f'<div style="font-size:18px;font-weight:800;">{word} sold for {_h(event_name)}</div></td></tr></table>'
    )
    body_html = (
        banner
        + _lead(f"People are showing up for you. Your next milestone is <b>{nxt} tickets</b>. A quick post or a message in your community group usually helps.")
        + _btn_row(_btn(share, "Share event"), _btn(dash, "See sales", primary=False))
        + _small("Milestone emails go out at 1, 10, 25 and 50 tickets, then every 100. "
                 f'<a href="{_settings_url()}" style="color:{BRAND_DARK};font-weight:700;text-decoration:none;">Turn them off in Settings</a>.')
    )
    html = _shell(
        "", None, body_html,
        f"You&#8217;re getting this because you host {_h(event_name)} on Byro.",
        preheader="Nice work. Keep it going.",
    )
    text = (
        f"{milestone} {word} sold for {event_name}\n\nPeople are showing up for you. Your next milestone is {nxt} tickets. "
        f"A quick post or a message in your community group usually helps.\n\nShare event: {share}\nSee sales: {dash}\n\n"
        f"Milestone emails go out at 1, 10, 25 and 50 tickets, then every 100. Turn them off in Settings: {_settings_url()}\n\n"
        "Byro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{milestone} {word} sold for {event_name}", "html": html, "text": text}


def event_published_email(name, event_name, date, time, location, event_url, share_cta_url=None, is_first_event=True,
                          tickets_label=None, manage_url=None):
    """To the organiser, the moment an event goes live: share it."""
    from urllib.parse import quote
    manage = manage_url or event_url
    when = " · ".join(x for x in [date, time] if x)
    share_text = quote(f"{event_name}\n{event_url}")
    wa = f"https://wa.me/?text={share_text}"
    x = f"https://twitter.com/intent/tweet?text={quote(event_name)}&url={quote(event_url)}"

    rows = [("Date", _h(when))]
    if location:
        rows.append(("Venue", _h(location)))
    if tickets_label:
        rows.append(("Tickets", _h(tickets_label)))

    share_html = (
        f'<div style="font-size:15px;font-weight:800;color:{INK};padding-bottom:10px;">Share it now</div>'
        f'<table cellpadding="0" cellspacing="0" style="width:100%;margin:0 0 20px;"><tr>'
        f'<td width="50%" style="padding-right:5px;"><a href="{wa}" style="display:block;padding:15px 12px;line-height:20px;border:1px solid #D5DBE5;border-radius:26px;text-align:center;font-size:15px;font-weight:700;color:{INK};text-decoration:none;">WhatsApp</a></td>'
        f'<td width="50%" style="padding-left:5px;"><a href="{x}" style="display:block;padding:15px 12px;line-height:20px;border:1px solid #D5DBE5;border-radius:26px;text-align:center;font-size:15px;font-weight:700;color:{INK};text-decoration:none;">Post on X</a></td>'
        f'</tr></table>'
    )
    body_html = (
        _lead("Your event page is up and tickets are on sale.")
        + share_html + _rows(rows)
        + _btn_row(_btn(event_url, "View event page"), _btn(manage, "Manage event", primary=False))
        + _small("Sharing in the first hour helps early sales, and early sales help your event show up on Discover.")
    )
    html = _shell(
        _badge("Live", MONEY, MONEY_BG),
        "",  # the subject line already says this
        body_html,
        "You&#8217;re getting this because you published an event on Byro.",
        preheader="Your event page is up. Share the link to start selling.",
    )
    text = (
        f"{event_name} is live\n\nYour event page is up and tickets are on sale.\n\n"
        f"Share on WhatsApp: {wa}\nPost on X: {x}\n\n"
        + "".join(f"{label}: {value}\n" for label, value in [("Date", when), ("Venue", location), ("Tickets", tickets_label)] if value)
        + f"\nView event page: {event_url}\nManage event: {manage}\n\n"
        "Sharing in the first hour helps early sales, and early sales help your event show up on Discover.\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{event_name} is live", "html": html, "text": text}


def follower_new_event_email(name, organizer_name, event_name, date, time, location, event_url,
                             tickets_label=None, unfollow_url=None, community_url=None):
    """To everyone who follows an organiser, when they publish a new event."""
    when = " \u00b7 ".join(x for x in [date, time] if x)
    rows = [("Date", _h(when))]
    if location:
        rows.append(("Venue", _h(location)))
    if tickets_label:
        rows.append(("Tickets", _h(tickets_label)))
    organiser = _h(organizer_name)
    hello = f"Hi {_h(_first(name))}, " if name else ""
    body_html = (
        _lead(f"{hello}{organiser} just announced a new event.")
        + _rows(rows)
        + _btn_row(_btn(event_url, "Get tickets"), _btn(community_url, f"See {organiser}", primary=False) if community_url else "")
    )
    unfollow = (
        f' <a href="{unfollow_url}" style="color:{MUTED};text-decoration:underline;">Unfollow</a> to stop these emails.'
        if unfollow_url else ""
    )
    html = _shell(
        _badge("New event", BRAND, BRAND_BG),
        f"{_h(event_name)}",
        body_html,
        f"You&#8217;re getting this because you follow {organiser} on Byro.{unfollow}",
        preheader=f"{organizer_name} just announced {event_name}.",
    )
    text = (
        f"{organizer_name} just announced a new event: {event_name}\n\n"
        + "".join(f"{label}: {value}\n" for label, value in [("Date", when), ("Venue", location), ("Tickets", tickets_label)] if value)
        + f"\nGet tickets: {event_url}\n"
        + (f"\nUnfollow: {unfollow_url}\n" if unfollow_url else "")
        + "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{organizer_name} is hosting {event_name}", "html": html, "text": text}


def merge_name(text, name):
    """Swap {{name}} for the recipient's first name, or "there" when we don't have one. Organisers opt in by typing it."""
    import re
    first = (str(name or "").strip().split() or [""])[0] or "there"
    return re.sub(r"\{\{\s*name\s*\}\}", lambda _m: first, str(text or ""), flags=re.IGNORECASE)


def organizer_message_email(name, organizer_name, kind, subject, body, event=None, unfollow_url=None,
                            community_url=None, is_test=False):
    """
    An organiser's own message to their community, exactly as they wrote it. There is no automatic greeting;
    {{name}} in the subject or message becomes the recipient's first name. `event` (a dict) adds an event card.
    """
    subject = merge_name(subject, name)
    from . import message_html
    from .message_format import blocks, inline_html, to_text
    if message_html.looks_like_html(body):
        # Written in the rich-text editor: HTML, cleaned to the tags it can make. {{name}} is filled in inside
        # each piece of text, where the name is escaped, so it can never add markup.
        html_paras = message_html.to_email_html(
            body, INK, BODY, BRAND, HAIRLINE, merge=lambda t: merge_name(t, name),
        )
        text_paras = message_html.to_text(body, merge=lambda t: merge_name(t, name))
    else:
        body = merge_name(body, name)
        link_style = f"color:{BRAND};text-decoration:underline;"
        html_paras = ""
        for block_kind, value in blocks(body):
            if block_kind == "ul":
                items = "".join(f'<li style="margin:0 0 6px;">{inline_html(i, link_style)}</li>' for i in value)
                html_paras += (f'<ul style="margin:0 0 20px;padding-left:22px;font-size:16px;line-height:1.6;'
                               f'color:{BODY};">{items}</ul>')
            else:
                html_paras += _lead("<br>".join(inline_html(line, link_style) for line in value.split("\n")))
        text_paras = to_text(body)
    paragraphs = [p for p in text_paras.split("\n\n") if p.strip()]
    organiser = _h(organizer_name)
    card = ""
    if event and kind == "update":
        # An update goes to people who already have a ticket: no date, time or venue (the organiser says what
        # changed in the message), just a button to their own ticket (the event page when there isn't one, as
        # in the organiser's test copy).
        card = _btn_row(_btn(event.get("ticket_url") or event["url"], "View ticket"))
    elif event:
        when = " \u00b7 ".join(x for x in [event.get("date"), event.get("time")] if x)
        rows = [("Date", _h(when))] if when else []
        if event.get("location"):
            rows.append(("Venue", _h(event["location"])))
        card = (_rows(rows) if rows else "") + _btn_row(_btn(event["url"], "Get tickets"))
    elif community_url:
        card = _btn_row(_btn(community_url, f"See {organiser}", primary=False))
    badge = _badge("Event update", BRAND, BRAND_BG) if kind == "update" else _badge("Announcement", BRAND, BRAND_BG)
    if kind == "update":
        footer = "You&#8217;re getting this because you have a ticket for this event."
    else:
        unfollow = (
            f' <a href="{unfollow_url}" style="color:{MUTED};text-decoration:underline;">Unfollow</a> to stop these emails.'
            if unfollow_url else ""
        )
        footer = f"You&#8217;re getting this because you follow {organiser} on Byro.{unfollow}"
    # The subject is already the email's subject line, so it isn't repeated as a heading inside.
    html = _shell(
        badge,
        "",
        html_paras + card,
        footer,
        # Organiser text: escape it, it is put in the page as it stands.
        preheader=_h((paragraphs[0] if paragraphs else subject)[:110]),
    )
    text = f"{text_paras}\n"
    if event and kind == "update":
        text += f"\nView ticket: {event.get('ticket_url') or event['url']}\n"
    elif event:
        text += f"\nGet tickets: {event['url']}\n"
    if kind != "update" and unfollow_url:
        text += f"\nUnfollow: {unfollow_url}\n"
    text += f"\n{organizer_name} via Byro"
    return {"subject": f"[Test] {subject}" if is_test else subject, "html": html, "text": text}


def cohost_invite_email(event_name, inviter_name, event_url, is_new_user=False, role="manager", invitee_email="",
                        date="", time="", location=""):
    """Invite to co-host. Managers can edit; check-in helpers can only see guests and check them in."""
    when = " · ".join(x for x in [date, time, location] if x)
    if role == "checkin":
        can = ["See the guest list and check people in", "You won&#8217;t be able to edit the event", "You won&#8217;t see payouts or bank details"]
        can_text = ["See the guest list and check people in", "You won't be able to edit the event", "You won't see payouts or bank details"]
    else:
        can = ["See the guest list and check people in", "Edit event details and share the event", "You won&#8217;t see payouts or bank details"]
        can_text = ["See the guest list and check people in", "Edit event details and share the event", "You won't see payouts or bank details"]

    inviter = _h(inviter_name)
    body_html = (
        (_lead(_h(when)) if when else "")
        + _callout("As a co-host you can", can)
        + _btn_row(_btn(event_url, "Accept invite" if is_new_user else "Open event"))
        + _small("Not expecting this? Just ignore this email. Nothing changes unless you accept.")
        + (_small("If you don&#8217;t have a Byro account yet, you can create one when you accept.") if is_new_user else "")
    )
    html = _shell(
        _badge("Invite", NEUTRAL, NEUTRAL_BG),
        "",  # the subject line already says this
        body_html,
        f"You&#8217;re getting this because {inviter} added this email as a co-host.",
        preheader="Accept to help manage the event and check guests in.",
    )
    text = (
        f"{inviter_name} invited you to co-host {event_name}\n\n" + (f"{when}\n\n" if when else "")
        + "As a co-host you can:\n" + "".join(f"- {c}\n" for c in can_text)
        + f"\n{'Accept invite' if is_new_user else 'Open event'}: {event_url}\n\n"
        "Not expecting this? Just ignore this email. Nothing changes unless you accept.\n"
        + ("If you don't have a Byro account yet, you can create one when you accept.\n" if is_new_user else "")
        + "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{inviter_name} invited you to co-host {event_name}", "html": html, "text": text}


def team_invite_email(inviter_name, community_name, role, accept_url, is_new_user=False):
    """Invite to someone's whole team: co-host or door staff, across all their events."""
    if role == "checkin":
        what = "Door staff"
        can = ["Check people in at the door", "See the guest list for events", "You won&#8217;t be able to edit events or see sales"]
        can_text = ["Check people in at the door", "See the guest list for events", "You won't be able to edit events or see sales"]
    else:
        what = "Co-host"
        can = ["Create and edit events, and see sales and guests", "Message followers and check people in", "You won&#8217;t see payouts or bank details"]
        can_text = ["Create and edit events, and see sales and guests", "Message followers and check people in", "You won't see payouts or bank details"]
    inviter = _h(inviter_name)
    community = _h(community_name)
    body_html = (
        _lead(f"{inviter} invited you to join <b>{community}</b> as {what.lower()}. It covers all their events, including new ones.")
        + _callout(f"As {what.lower()} you can", can)
        + _btn_row(_btn(accept_url, "Accept invite" if is_new_user else "Open Byro"))
        + _small("Not expecting this? Ignore this email. Nothing changes unless you accept.")
        + (_small("If you don&#8217;t have a Byro account yet, you can create one when you accept.") if is_new_user else "")
    )
    html = _shell(
        _badge("Team invite", NEUTRAL, NEUTRAL_BG),
        "",
        body_html,
        f"You&#8217;re getting this because {inviter} added this email to their team.",
        preheader=f"Join {community} as {what.lower()}.",
    )
    text = (
        f"{inviter_name} invited you to join {community_name} as {what.lower()}\n\n"
        "It covers all their events, including new ones.\n\n"
        f"As {what.lower()} you can:\n" + "".join(f"- {c}\n" for c in can_text)
        + f"\n{'Accept invite' if is_new_user else 'Open Byro'}: {accept_url}\n\n"
        "Not expecting this? Ignore this email. Nothing changes unless you accept.\n"
        + ("If you don't have a Byro account yet, you can create one when you accept.\n" if is_new_user else "")
        + "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{inviter_name} invited you to join {community_name} on Byro", "html": html, "text": text}


def event_claim_email(event_name, sender_name, claim_url, date="", time="", location="", expires_on=""):
    """Tell an organiser Byro has set up their event, with a link to claim it."""
    when = " · ".join(x for x in [date, time, location] if x)
    sender = _h(sender_name)
    steps = [
        "Select Claim your event, then sign in or create an account",
        "Set up your profile with your name and username",
        "Review the event, change anything you like and publish when you&#8217;re ready",
    ]
    steps_text = [
        "Select Claim your event, then sign in or create an account",
        "Set up your profile with your name and username",
        "Review the event, change anything you like and publish when you're ready",
    ]
    valid = f" This link works until {expires_on} and can be used once." if expires_on else " This link can be used once."
    body_html = (
        (_lead(_h(when)) if when else "")
        + _callout("To claim it", steps)
        + _btn_row(_btn(claim_url, "Claim your event"))
        + _small(f"Nothing goes live until you publish.{valid}")
        + _small("Questions? Reply to this email. Not expecting this? You can ignore it.")
    )
    html = _shell(
        _badge("Your event", NEUTRAL, NEUTRAL_BG),
        "",
        body_html,
        f"You&#8217;re getting this because {sender} set up an event on Byro for this email address.",
        preheader="We set up your event. Claim it to make it yours.",
    )
    text = (
        f"{sender_name} set up {event_name} for you on Byro\n\n" + (f"{when}\n\n" if when else "")
        + "To claim it:\n" + "".join(f"- {c}\n" for c in steps_text)
        + f"\nClaim your event: {claim_url}\n\n"
        f"Nothing goes live until you publish.{valid}\n"
        "Questions? Reply to this email. Not expecting this? You can ignore it.\n"
        "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"We set up {event_name} for you on Byro", "html": html, "text": text}


def newsletter_confirm_email(confirm_url, expires_hours=48):
    """Right after someone presses Subscribe: confirm the address before they join the list."""
    body_html = (
        _lead("Tap the button to start getting the week&#8217;s best events near you, once a week.")
        + _btn_row(_btn(confirm_url, "Confirm my subscription"))
        + _small(f"This link expires in {expires_hours} hours. Didn&#8217;t sign up? Ignore this email and you won&#8217;t hear from us.")
    )
    html = _shell(
        "",
        "Confirm your email",
        body_html,
        "You&#8217;re getting this because someone entered this address on usebyro.com.",
        preheader="One tap and you&#8217;ll get the week&#8217;s best events by email.",
    )
    text = (
        "Tap the link to start getting the week's best events near you, once a week.\n\n"
        f"Confirm my subscription: {confirm_url}\n\n"
        f"This link expires in {expires_hours} hours. Didn't sign up? Ignore this email and you won't hear from us.\n"
        "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": "Confirm your Byro subscription", "html": html, "text": text}


def email_change_confirm_email(new_email, confirm_url, expires_on=""):
    """To the NEW address: confirm it is yours so Byro can move your account here."""
    valid = f" This link works until {expires_on} and can be used once." if expires_on else " This link can be used once."
    body_html = (
        _lead("The Byro team is changing the email on your account to this address. "
              "Confirm it&#8217;s yours and everything stays as it is: your tickets, stamps, events and community.")
        + _btn_row(_btn(confirm_url, "Confirm this email"))
        + _small(f"Nothing changes until you confirm.{valid}")
        + _small("Not expecting this? You can ignore it and nothing will change.")
    )
    html = _shell(
        _badge("Your account", NEUTRAL, NEUTRAL_BG),
        "",
        body_html,
        f"You&#8217;re getting this because Byro was asked to use {_h(new_email)} on an account.",
        preheader="Confirm this email to keep your Byro account and everything in it.",
    )
    text = (
        "The Byro team is changing the email on your account to this address. "
        "Confirm it's yours and everything stays as it is: your tickets, stamps, events and community.\n\n"
        f"Confirm this email: {confirm_url}\n\n"
        f"Nothing changes until you confirm.{valid}\n"
        "Not expecting this? You can ignore it and nothing will change.\n"
        "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": "Confirm your new email on Byro", "html": html, "text": text}


def email_changed_notice_email(old_email, new_email):
    """To the OLD address once the change is done, so a change nobody asked for gets noticed."""
    body_html = (
        _lead(f"The email on your Byro account was changed from {_h(old_email)} to {_h(new_email)}. "
              "You&#8217;ll sign in with the new address from now on. Your tickets, stamps and events came with you.")
        + _small("Didn&#8217;t ask for this? Reply to this email right away and we&#8217;ll look into it.")
    )
    html = _shell(
        _badge("Your account", NEUTRAL, NEUTRAL_BG),
        "",
        body_html,
        "You&#8217;re getting this because this address was on a Byro account.",
        preheader="The email on your Byro account was changed.",
    )
    text = (
        f"The email on your Byro account was changed from {old_email} to {new_email}. "
        "You'll sign in with the new address from now on. Your tickets, stamps and events came with you.\n\n"
        "Didn't ask for this? Reply to this email right away and we'll look into it.\n"
        "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": "Your Byro email was changed", "html": html, "text": text}


def ticket_transfer_email(sender_name, recipient_name, event_name, date, time, location, accept_url):
    """To someone a ticket holder is giving their ticket to."""
    sender = sender_name or "Someone"
    body_html = (
        _lead(f"Hi {_h(_first(recipient_name) or 'there')}, {_h(sender)} is giving you their ticket.")
        + _rows(_event_rows(event_name, date, time, location))
        + _btn_row(_btn(accept_url, "Accept ticket"))
        + _small("Not expecting this? Just ignore this email. Nothing changes unless you accept.")
    )
    html = _shell(
        _badge("Ticket", NEUTRAL, NEUTRAL_BG),
        "",  # the subject line already says this
        body_html,
        f"You&#8217;re getting this because {_h(sender)} sent a ticket to this email on Byro.",
        preheader="Accept it and the ticket is yours.",
    )
    text = (
        f"Hi {_first(recipient_name) or 'there'},\n\n{sender} is giving you their ticket.\n\n"
        + _event_text(event_name, date, time, location)
        + f"\nAccept ticket: {accept_url}\n\n"
        "Not expecting this? Just ignore this email. Nothing changes unless you accept.\n\n"
        "Byro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{sender} sent you a ticket to {event_name}", "html": html, "text": text}


def _ordinal(n):
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def thanks_for_coming_email(name, event_name, stamp_number, stamp_image_url, passport_url,
                            organizer_name="", community_url="", follows=False, has_account=True):
    """The morning after: the stamp they collected, as an image (email apps drop CSS borders and rotation)."""
    first = stamp_number <= 1
    count_line = "Your first stamp. Your passport starts here." if first else (
        f"That&#8217;s your {_ordinal(stamp_number)} stamp. It&#8217;s in your passport with the rest."
    )
    count_text = "Your first stamp. Your passport starts here." if first else (
        f"That's your {_ordinal(stamp_number)} stamp. It's in your passport with the rest."
    )
    passport_label = "See your passport" if has_account else "Create your passport"
    buttons = []
    if organizer_name and community_url:
        org_label = f"See what&#8217;s next from {_h(organizer_name)}" if follows else f"Follow {_h(organizer_name)}"
        buttons.append(_btn(community_url, org_label))
    buttons.append(_btn(passport_url, passport_label, primary=not buttons))
    body_html = (
        f'<div style="margin:0 0 24px;"><img src="{stamp_image_url}" width="200" height="200" '
        f'alt="Your stamp for {_h(event_name)}" style="display:block;width:200px;height:200px;border:0;"></div>'
        + _lead(f"Hi {_h(_first(name) or 'there')}, {count_line}")
        + _btn_row(*buttons)
    )
    html = _shell(
        "", f"Thanks for coming to {_h(event_name)}", body_html,
        f"You&#8217;re getting this because you checked in at {_h(event_name)}.",
        preheader=count_line,
    )
    org_text = ""
    if organizer_name and community_url:
        org_text = f"{'See what' + chr(39) + 's next from' if follows else 'Follow'} {organizer_name}: {community_url}\n"
    text = (
        f"Hi {_first(name) or 'there'},\n\nThanks for coming to {event_name}. {count_text}\n\n"
        + org_text + f"{passport_label}: {passport_url}\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"Thanks for coming to {event_name}", "html": html, "text": text}


def _payout_destination(bank_name, account_number):
    last4 = (account_number or "")[-4:]
    return f"{_h(bank_name)} ••••{last4}" if last4 else _h(bank_name)


def payout_requested_email(name, amount, bank_name, account_number, event_name=None, requested_at=None,
                           reference=None, payouts_url=None):
    """To the organiser, right after they ask for a payout."""
    shown = _money(amount)
    url = payouts_url or "https://usebyro.com/dashboard/payouts"
    rows = [("To", _payout_destination(bank_name, account_number))]
    if requested_at:
        rows.append(("Requested", _h(requested_at)))
    if reference:
        rows.append(("Reference", _h(reference)))

    amount_block = (
        f'<div style="margin:0 0 20px;"><div style="font-size:13px;font-weight:800;letter-spacing:0.08em;color:{MUTED};">AMOUNT</div>'
        f'<div style="font-family:{DISPLAY_STACK};font-size:44px;font-weight:700;color:{INK};line-height:1.2;">{shown}</div></div>'
    )
    body_html = (
        _lead("We&#8217;re processing it today.") + amount_block + _rows(rows)
        + _timeline([("Requested", "Just now", True), ("Approved", "Today", False),
                     ("Paid to your bank", "We&#8217;ll email you when it lands", False)])
        + '<div style="height:14px;"></div>'
        + _btn_row(_btn(url, "View payouts", primary=False))
    )
    html = _shell(
        _badge("Payout", TIME, TIME_BG),
        "",  # the subject line already says this
        body_html,
        "You&#8217;re getting this because a payout was requested from your Byro account. Didn&#8217;t request it? Reply right away.",
        preheader="We&#8217;re processing it today. Here&#8217;s what happens next.",
    )
    text = (
        f"We got your payout request\n\nWe're processing it today.\n\nAmount: {shown}\n"
        + "".join(f"{label}: {value}\n" for label, value in [("To", f'{bank_name} ••••{(account_number or "")[-4:]}'), ("Requested", requested_at), ("Reference", reference)] if value)
        + "\nRequested: just now\nApproved: today\nPaid to your bank: we'll email you when it lands\n\n"
        f"View payouts: {url}\n\nIf you didn't request this, reply right away.\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"We got your payout request for {shown}", "html": html, "text": text}


def payout_completed_email(name, amount, bank_name, account_number, event_name=None, paid_on=None,
                           reference=None, payouts_url=None):
    """To the organiser, once a payout has been paid."""
    shown = _money(amount)
    url = payouts_url or "https://usebyro.com/dashboard/payouts"
    rows = [("To", _payout_destination(bank_name, account_number))]
    if paid_on:
        rows.append(("Paid on", _h(paid_on)))
    if reference:
        rows.append(("Reference", _h(reference)))

    banner = (
        f'<table cellpadding="0" cellspacing="0" style="width:100%;margin:0 0 20px;"><tr><td style="background:#E3F5EC;border-radius:20px;padding:24px;">'
        f'<table cellpadding="0" cellspacing="0"><tr><td style="background:#ffffff;border-radius:999px;padding:6px 12px;color:#1F6B47;font-size:12px;font-weight:800;letter-spacing:0.08em;">PAID</td></tr></table>'
        f'<div style="font-family:{DISPLAY_STACK};font-size:52px;font-weight:700;line-height:1.1;color:{INK};padding-top:6px;">{shown}</div>'
        f'<div style="font-size:16px;font-weight:700;color:#1F6B47;">has been sent to your bank</div></td></tr></table>'
    )
    body_html = (
        banner + _rows(rows)
        + _small("Depending on your bank, it can take a little while to show in your account. If it hasn&#8217;t arrived after 24 hours, reply with the reference above.")
        + _btn_row(_btn(url, "View payouts", primary=False))
    )
    html = _shell(
        "", None, body_html,
        "You&#8217;re getting this because you requested a payout from your Byro account.",
        preheader="Your payout is complete.",
    )
    text = (
        f"{shown} has been sent to your bank\n\n"
        + "".join(f"{label}: {value}\n" for label, value in [("To", f'{bank_name} ••••{(account_number or "")[-4:]}'), ("Paid on", paid_on), ("Reference", reference)] if value)
        + "\nDepending on your bank, it can take a little while to show in your account. If it hasn't arrived after 24 hours, "
        f"reply with the reference above.\n\nView payouts: {url}\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{shown} has been sent to your bank", "html": html, "text": text}


def ticket_voided_email(name, event_name, reason=""):
    """To the holder of a free ticket Byro support voided."""
    body_html = (
        _lead(f"Hi {_h(name or 'there')}, your ticket for {_h(event_name)} has been cancelled.")
        + (_rows([("Reason", _h(reason))]) if reason else "")
        + _small("The ticket no longer works at the door. If you think this is a mistake, reply to this email.")
    )
    html = _shell(
        _badge("Ticket", BRAND, BRAND_BG),
        "Your ticket was cancelled",
        body_html,
        "",
        preheader=f"Your ticket for {event_name} was cancelled.",
    )
    text = (
        f"Hi {name or 'there'},\n\nYour ticket for {event_name} has been cancelled."
        + (f"\nReason: {reason}" if reason else "")
        + "\n\nThe ticket no longer works at the door. If you think this is a mistake, reply to this email.\n\n"
        "Byro Team\nsupport@usebyro.com"
    )
    return {"subject": f"Your ticket for {event_name} was cancelled", "html": html, "text": text}


def order_refunded_email(name, event_name, refund_amount, reason=""):
    """To a buyer whose order Byro support refunded. The event itself is still on."""
    amount = _money(refund_amount)
    body_html = (
        _lead(f"Hi {_h(name or 'there')}, we&#8217;ve refunded your order for {_h(event_name)}.")
        + _rows([("Refund", _h(amount))] + ([("Reason", _h(reason))] if reason else []))
        + _small("It goes back to the card or account you paid with. Your bank usually shows it within 3 to 10 working days. "
                 "Byro&#8217;s service fee and the payment charge aren&#8217;t refunded. Your tickets for this order no longer work.")
    )
    html = _shell(
        _badge("Refund", BRAND, BRAND_BG),
        "Your refund is on its way",
        body_html,
        "",
        preheader=f"{amount} is on its way back to you.",
    )
    text = (
        f"Hi {name or 'there'},\n\nWe've refunded your order for {event_name}: {amount}."
        + (f"\nReason: {reason}" if reason else "")
        + "\n\nIt goes back to the card or account you paid with, usually within 3 to 10 working days. "
        "Byro's service fee and the payment charge aren't refunded. Your tickets for this order no longer work.\n\n"
        "Byro Team\nsupport@usebyro.com"
    )
    return {"subject": f"Your refund for {event_name}", "html": html, "text": text}


def event_changed_email(name, event_name, changes, event_url=None, ticket_url=None):
    """
    To everyone holding a ticket when the organiser changes the date, time, place or joining link.

    `changes` is a list of (label, old, new) text, e.g. ("Date", "Sat, 24 Oct 2026", "Fri, 14 Nov 2026").
    An empty `old` shows only the new value, so nobody follows an old joining link by mistake.
    """
    def shown(old, new):
        value = _join_link(new) if new.startswith(("https://", "http://")) else f"<b>{_h(new)}</b>"
        return f"{_h(old)} &#8594; {value}" if old else value
    rows = [(label, shown(old, new)) for label, old, new in changes]
    buttons = []
    if ticket_url:
        buttons.append(_btn(ticket_url, "View your ticket"))
    if event_url:
        buttons.append(_btn(event_url, "Event details", primary=not ticket_url))
    body_html = (
        _lead(f"Hi {_h(name or 'there')}, the organiser has changed the details of <b>{_h(event_name)}</b>.")
        + _rows(rows)
        + _small("Your ticket is still valid. You don&#8217;t need to do anything.")
        + (_btn_row(*buttons) if buttons else "")
    )
    html = _shell(
        _badge("Event update", TIME, TIME_BG),
        f"{_h(event_name)} has changed",
        body_html,
        "You&#8217;re getting this because you hold a ticket to this event.",
        preheader="The event details were updated. Your ticket is still valid.",
    )
    text = (
        f"Hi {name or 'there'},\n\nThe organiser has changed the details of {event_name}.\n\n"
        + "".join(f"{label}: {old} -> {new}\n" if old else f"{label}: {new}\n" for label, old, new in changes)
        + "\nYour ticket is still valid. You don't need to do anything.\n"
        + (f"\nYour ticket: {ticket_url}" if ticket_url else "")
        + (f"\nEvent details: {event_url}" if event_url else "")
        + "\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{event_name} has changed", "html": html, "text": text}


def event_cancelled_email(name, event_name, date, time, location, reason, refund_amount=None,
                          refund_state='arranged', event_url=None):
    """
    Sent to people holding a ticket when an organiser cancels an event.

    `refund_amount` is the ticket price coming back to this person (a Decimal),
    or None for free tickets and for people who did not pay. Byro's service fee
    and the payment charge are not refundable, and the email says so.

    `refund_state` says how far the refund has got:
      'arranged' - sent when the event is cancelled: the refund is being arranged
      'sent'     - sent once the refund has actually gone to the payment provider

    The organiser's reason is free text, so it is escaped here.
    """
    from html import escape

    safe_name = escape(name or "there")
    safe_event = escape(event_name)
    safe_reason = escape(reason or "").strip()
    page_url = event_url or "https://usebyro.com"

    when = ", ".join(part for part in [date, time] if part)
    where = f" at {escape(location)}" if location else ""

    reason_html = (
        f"""<p style="color:{BODY};font-size:15px;line-height:1.6;margin:0 0 20px;"><strong style="color:{INK};">Reason from the organiser:</strong> {safe_reason}</p>"""
        if safe_reason else ""
    )

    if refund_amount is not None:
        amount = f"₦{refund_amount:,.2f}".replace(".00", "")
        fees_note = (
            "That is the ticket price you paid, after any discount code. Byro&#8217;s service fee and the "
            "payment processing charge cannot be refunded."
        )
        if refund_state == 'sent':
            how_html = (
                f"{fees_note} Your refund has been sent to the card or bank account you paid with. "
                "It usually shows up within 3 to 10 working days, depending on your bank."
            )
            how_text = (
                "That is the ticket price you paid, after any discount code. Byro's service fee and the payment "
                "processing charge cannot be refunded. Your refund has been sent to the card or bank account you "
                "paid with. It usually shows up within 3 to 10 working days, depending on your bank.\n\n"
            )
            label = "Refund sent"
            headline = f"Your refund for {event_name} has been sent."
            subject = f"Your refund of {amount} for {event_name} has been sent"
        else:
            how_html = (
                f"{fees_note} We will send it to the card or bank account you paid with, and we will email you "
                "again as soon as it has been sent. There is nothing you need to do."
            )
            how_text = (
                "That is the ticket price you paid, after any discount code. Byro's service fee and the payment "
                "processing charge cannot be refunded. We will send it to the card or bank account you paid with "
                "and email you again as soon as it has been sent. There is nothing you need to do.\n\n"
            )
            label = "Your refund is being arranged"
            headline = f"{event_name} was cancelled. Your refund is being arranged."
            subject = f"{event_name} has been cancelled: your refund of {amount}"
        money_html = f"""
        <table cellpadding="0" cellspacing="0" style="width:100%;background:{SURFACE};border:1px solid {BORDER};border-radius:18px;margin:0 0 20px;">
          <tr>{_cell(label, amount, colspan=2)}</tr>
        </table>
        <p style="color:{BODY};font-size:14px;line-height:1.6;margin:0 0 24px;">{how_html}</p>"""
        money_text = f"{label}: {amount}\n{how_text}"
    else:
        money_html = f"""<p style="color:{BODY};font-size:14px;line-height:1.6;margin:0 0 24px;">
          Your ticket is no longer valid and nothing further is needed from you.
        </p>"""
        money_text = "Your ticket is no longer valid and nothing further is needed from you.\n\n"
        headline = f"{event_name} has been cancelled."
        subject = f"{event_name} has been cancelled"

    if refund_state == 'sent' and refund_amount is not None:
        intro_html = f"""<p style="color:{BODY};font-size:15px;line-height:1.6;margin:0 0 20px;">
          Hi {safe_name}, your refund for <strong style="color:{INK};">{safe_event}</strong>, which the organiser cancelled, is on its way.
        </p>"""
        intro_text = f"Hi {name or 'there'},\n\nYour refund for {event_name}, which the organiser cancelled, is on its way.\n\n"
        reason_html, reason_text = "", ""
    else:
        intro_html = f"""<p style="color:{BODY};font-size:15px;line-height:1.6;margin:0 0 20px;">
          Hi {safe_name}, we&#8217;re sorry: the organiser has cancelled <strong style="color:{INK};">{safe_event}</strong>
          ({escape(when)}{where}).
        </p>"""
        intro_text = (
            f"Hi {name or 'there'},\n\n"
            f"We're sorry: the organiser has cancelled {event_name} ({when}{' at ' + location if location else ''}).\n\n"
        )
        reason_text = f"Reason from the organiser: {reason}\n\n" if reason else ""

    body_html = f"""
        {intro_html}
        {reason_html}
        {money_html}
        {_text_link(page_url, "See the event page")}
    """

    html = _shell(
        _badge("Refund sent" if (refund_state == 'sent' and refund_amount is not None) else "Cancelled", "#8A1C1C", "#FDECEC"),
        "",  # the subject line already says this
        body_html,
        "You&#8217;re getting this because you held a ticket for this event on Byro.",
    )

    text = (
        intro_text + reason_text + money_text
        + f"Event page: {page_url}\n\n"
        "Byro Team\nsupport@usebyro.com"
    )

    return {"subject": subject, "html": html, "text": text}


def refunds_awaiting_email(event_name, owner_email, order_count, total, admin_url):
    """To the Byro team: an organiser cancelled an event, and its refunds need sending."""
    from html import escape

    amount = f"₦{total:,.2f}".replace(".00", "")
    body_html = f"""
        <p style="color:{BODY};font-size:15px;line-height:1.6;margin:0 0 20px;">
          <strong style="color:{INK};">{escape(event_name)}</strong> (organiser: {escape(owner_email)}) was cancelled.
          {order_count} refund{'s' if order_count != 1 else ''} totalling <strong style="color:{INK};">{amount}</strong>
          {'are' if order_count != 1 else 'is'} waiting for you to send. Check the Bachs balance first, then approve them in the admin panel.
        </p>
        {_button(admin_url, "Open refunds", BRAND)}
    """
    html = _shell(_badge("Refunds waiting", TIME, TIME_BG), "Refunds need sending", body_html,
                  "Internal notice for the Byro team.")
    text = (
        f"{event_name} (organiser: {owner_email}) was cancelled.\n"
        f"{order_count} refund(s) totalling {amount} are waiting for you to send.\n"
        f"Check the Bachs balance first, then approve them: {admin_url}\n"
    )
    return {"subject": f"Refunds to send: {event_name} was cancelled ({amount})", "html": html, "text": text}


# ---------------------------------------------------------------------------
# Suspension: an admin pauses an event while the team checks it, then clears it
# ---------------------------------------------------------------------------

def _event_rows(event_name, date, time, location):
    when = " · ".join(x for x in [date, time] if x)
    rows = [("Event", _h(event_name))]
    if when:
        rows.append(("Date", _h(when)))
    if location:
        rows.append(("Venue", _h(location)))
    return rows


def _event_text(event_name, date, time, location):
    when = " · ".join(x for x in [date, time] if x)
    return (
        f"Event: {event_name}\n" + (f"Date: {when}\n" if when else "") + (f"Venue: {location}\n" if location else "")
    )


def event_suspended_email(name, event_name, date, time, location, event_url=None):
    """To a ticket holder: the event is paused while Byro checks it. Their ticket is safe."""
    url = event_url or "https://usebyro.com"
    body_html = (
        _lead(f"Hi {_h(_first(name))}, we&#8217;ve paused <b>{_h(event_name)}</b> while our team takes a look, "
              "so tickets can&#8217;t be bought right now.")
        + _rows(_event_rows(event_name, date, time, location))
        + _callout("Already have a ticket?", [
            "<b>Your ticket is safe.</b> It&#8217;s still valid and you don&#8217;t need to do anything.",
            "<b>We&#8217;ll keep you posted.</b> You&#8217;ll get an email as soon as the event is back on or changes.",
            "<b>If it gets cancelled, you get a refund</b> to the way you paid, and we&#8217;ll email you when it&#8217;s sent.",
        ])
        + _btn_row(_btn(url, "View event page", primary=False))
    )
    html = _shell(
        _badge("Event on hold", TIME, TIME_BG),
        "",  # the subject line already says this
        body_html,
        f"You&#8217;re getting this because you hold a ticket for {_h(event_name)} on Byro.",
        preheader="Your ticket is safe. Nothing for you to do right now.",
    )
    text = (
        f"Hi {_first(name)},\n\nWe've paused {event_name} while our team takes a look, so tickets can't be bought right now.\n\n"
        + _event_text(event_name, date, time, location)
        + "\nAlready have a ticket?\n"
        "- Your ticket is safe. It's still valid and you don't need to do anything.\n"
        "- We'll keep you posted. You'll get an email as soon as the event is back on or changes.\n"
        "- If it gets cancelled, you get a refund to the way you paid, and we'll email you when it's sent.\n\n"
        f"Event page: {url}\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{event_name} is on hold", "html": html, "text": text}


def event_reinstated_email(name, event_name, date, time, location, event_url=None):
    """To a ticket holder: the check is done and the event is going ahead."""
    url = event_url or "https://usebyro.com"
    body_html = (
        _lead(f"Hi {_h(_first(name))}, good news: our team has finished looking at <b>{_h(event_name)}</b> "
              "and it&#8217;s going ahead. Your ticket is still valid and you don&#8217;t need to do anything.")
        + _rows(_event_rows(event_name, date, time, location))
        + _btn_row(_btn(url, "View event page"))
    )
    html = _shell(
        _badge("Back on", NEUTRAL, NEUTRAL_BG),
        "",  # the subject line already says this
        body_html,
        f"You&#8217;re getting this because you hold a ticket for {_h(event_name)} on Byro.",
        preheader="The event is going ahead and your ticket is still valid.",
    )
    text = (
        f"Hi {_first(name)},\n\nGood news: our team has finished looking at {event_name} and it's going ahead. "
        "Your ticket is still valid and you don't need to do anything.\n\n"
        + _event_text(event_name, date, time, location)
        + f"\nEvent page: {url}\n\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{event_name} is back on", "html": html, "text": text}


def organizer_event_suspended_email(name, event_name, date, time, location, event_url=None, dashboard_url=None):
    """To the organiser: their event is paused, why, and that our team will be in touch. No buttons: they reply."""
    from django.conf import settings
    terms_url = f"{(getattr(settings, 'FRONTEND_URL', '') or 'https://usebyro.com').rstrip('/')}/terms"
    body_html = (
        _lead(f"Hi {_h(_first(name))}, we&#8217;ve suspended <b>{_h(event_name)}</b> because it doesn&#8217;t currently "
              f'meet our <a href="{terms_url}" style="color:{BRAND_DARK};font-weight:700;text-decoration:none;">Terms of Service</a>. '
              "This is a pause, not a decision. We just need to ask you a few questions.")
        + _rows(_event_rows(event_name, date, time, location))
        + _callout("What this means for now", [
            "Ticket sales are paused, and the event page shows that it&#8217;s on hold.",
            "Tickets already sold stay valid, and attendees have been told.",
            "Payouts for this event may be held until we&#8217;ve sorted this out.",
        ])
        + _callout("What happens next", [
            "<b>Our team will reach out shortly</b> by email to ask a few questions about the event.",
            "<b>Once we have your answers,</b> we&#8217;ll let you know the outcome.",
            "<b>If everything checks out,</b> the event goes back on sale. If we can&#8217;t resolve it, the event may be "
            "cancelled and attendees refunded, as set out in our Terms.",
        ])
        + _lead("You don&#8217;t need to do anything right now. If you&#8217;d like to get in touch first, just reply to this email.")
    )
    html = _shell(
        _badge("Event suspended", TIME, TIME_BG),
        "",  # the subject line already says this
        body_html,
        f"You&#8217;re getting this because you&#8217;re the organiser of {_h(event_name)} on Byro.",
        preheader="Ticket sales are paused. Our team will be in touch shortly with a few questions.",
    )
    text = (
        f"Hi {_first(name)},\n\nWe've suspended {event_name} because it doesn't currently meet our Terms of Service "
        f"({terms_url}). This is a pause, not a decision. We just need to ask you a few questions.\n\n"
        + _event_text(event_name, date, time, location)
        + "\nWhat this means for now\n"
        "- Ticket sales are paused, and the event page shows that it's on hold.\n"
        "- Tickets already sold stay valid, and attendees have been told.\n"
        "- Payouts for this event may be held until we've sorted this out.\n\n"
        "What happens next\n"
        "- Our team will reach out shortly by email to ask a few questions about the event.\n"
        "- Once we have your answers, we'll let you know the outcome.\n"
        "- If everything checks out, the event goes back on sale. If we can't resolve it, the event may be cancelled "
        "and attendees refunded, as set out in our Terms.\n\n"
        "You don't need to do anything right now. If you'd like to get in touch first, just reply to this email.\n\n"
        "Byro Team\nsupport@usebyro.com"
    )
    return {"subject": f"Your event {event_name} has been suspended", "html": html, "text": text}


def organizer_event_reinstated_email(name, event_name, date, time, location, event_url=None, dashboard_url=None):
    """To the organiser: the review is done and the event is live again."""
    buttons = [_btn(event_url or "https://usebyro.com", "View event page")]
    if dashboard_url:
        buttons.append(_btn(dashboard_url, "Open dashboard", primary=False))
    body_html = (
        _lead(f"Hi {_h(_first(name))}, thanks for your patience. Our review of <b>{_h(event_name)}</b> is done "
              "and the event is live again. Ticket sales are open and the event page is back.")
        + _rows(_event_rows(event_name, date, time, location))
        + _btn_row(*buttons)
    )
    html = _shell(
        _badge("Back on", NEUTRAL, NEUTRAL_BG),
        "",  # the subject line already says this
        body_html,
        f"You&#8217;re getting this because you&#8217;re the organiser of {_h(event_name)} on Byro.",
        preheader="Your event is back on sale.",
    )
    text = (
        f"Hi {_first(name)},\n\nThanks for your patience. Our review of {event_name} is done and the event is live "
        "again. Ticket sales are open and the event page is back.\n\n"
        + _event_text(event_name, date, time, location)
        + f"\nEvent page: {event_url or 'https://usebyro.com'}\n"
        + (f"Dashboard: {dashboard_url}\n" if dashboard_url else "")
        + "\nByro Team\nsupport@usebyro.com"
    )
    return {"subject": f"{event_name} is live again", "html": html, "text": text}
