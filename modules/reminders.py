# modules/reminders.py
# Pure helpers for the Follow-Up Reminders web page.

from datetime import datetime, timedelta

from utils.helpers import load_clients, save_clients

DATE_FORMAT = "%m/%d/%Y"


def _parse(follow_up: str) -> datetime | None:
    try:
        return datetime.strptime(follow_up, DATE_FORMAT)
    except (TypeError, ValueError):
        return None


def categorize_reminders() -> dict:
    """
    Return a dict with three lists:
        overdue   — past-due and not marked complete
        upcoming  — due within the next 7 days
        completed — already marked complete
    Each entry is a dict: { client, due (datetime|None), days_delta }
    """
    today = datetime.today()
    soon = today + timedelta(days=7)

    overdue, upcoming, completed = [], [], []

    for client in load_clients():
        follow_up = client.get("follow_up_date")
        done = client.get("follow_up_complete", False)
        if not follow_up:
            continue

        due = _parse(follow_up)
        entry = {
            "client": client,
            "due": due,
            "days_delta": (due - today).days if due else None,
        }

        if done:
            completed.append(entry)
        elif due is None:
            # Invalid date — treat as upcoming so the user can see and fix it.
            upcoming.append(entry)
        elif due < today:
            overdue.append(entry)
        elif due <= soon:
            upcoming.append(entry)
        else:
            upcoming.append(entry)

    # Sort overdue oldest-first, upcoming soonest-first, completed newest-first.
    overdue.sort(key=lambda e: e["due"] or datetime.min)
    upcoming.sort(key=lambda e: e["due"] or datetime.max)
    completed.sort(key=lambda e: e["due"] or datetime.min, reverse=True)

    return {"overdue": overdue, "upcoming": upcoming, "completed": completed}


def set_follow_up(client_name: str, date_str: str, note: str = "") -> bool:
    """Set a follow-up date for the client. Returns True if a matching client was updated."""
    parsed = _parse(date_str)
    if not parsed:
        return False

    clients = load_clients()
    hit = False
    for c in clients:
        if c.get("name") == client_name:
            c["follow_up_date"] = date_str
            c["follow_up_complete"] = False
            if note:
                c["follow_up_note"] = note
            hit = True
    if hit:
        save_clients(clients)
    return hit


def mark_complete(client_name: str) -> bool:
    """Mark a client's follow-up as complete. Returns True if updated."""
    clients = load_clients()
    hit = False
    for c in clients:
        if c.get("name") == client_name and c.get("follow_up_date"):
            c["follow_up_complete"] = True
            c["follow_up_completed_date"] = datetime.today().strftime(DATE_FORMAT)
            hit = True
    if hit:
        save_clients(clients)
    return hit


def clear_follow_up(client_name: str) -> bool:
    """Remove follow-up info entirely. Returns True if a client was updated."""
    clients = load_clients()
    hit = False
    for c in clients:
        if c.get("name") == client_name:
            for key in ("follow_up_date", "follow_up_complete",
                        "follow_up_note", "follow_up_completed_date"):
                c.pop(key, None)
            hit = True
    if hit:
        save_clients(clients)
    return hit