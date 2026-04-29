# webapp/app.py
"""
CaseAssist (extended) — Flask web interface.

Run this file directly (or via run.bat) to start a local server at
http://127.0.0.1:5000/.
"""

import os
import sys
import threading
import webbrowser
from datetime import datetime, timedelta

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
except ImportError:
    pass

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, send_file, abort,
)

from utils.helpers import (
    load_clients, save_clients, save_client, find_client, export_to_text,
    update_client, delete_client,
)
from utils.resource_loader import match_resources, match_resources_ranked

from modules.appt import (
    APPT_CONDITIONS, APPT_ENGAGEMENT_QUESTIONS,
    build_appt_from_form, suggest_pathway,
)
from modules.intake import build_apat_from_form
from modules.pl_apat import build_plapat_from_form
from modules.cmaa import (
    build_cmaa_from_form,
    CMAA_CONFIDENCE, CMAA_TRAJECTORIES,
    CMAA_UNDERREPRESENTED, CMAA_RISK_FLAGS, CMAA_PRIORITY_OVERRIDES,
)

# Pass 3: non-AI admin pages.
from modules.reminders import (
    categorize_reminders, set_follow_up, mark_complete, clear_follow_up,
)
from modules.resource_manager import (
    group_by_category as group_resources_by_category,
    add_resource_from_form, remove_resource as remove_resource_record,
    update_resource_from_form, find_resource as find_resource_record,
    CATEGORIES as RESOURCE_CATEGORIES,
    _joined_tags,
)
from modules.statistics import compute_statistics, export_statistics_file
from modules.settings import load_settings, save_settings, mask_key, DEFAULT_MODEL
# Pass 2: AI-powered features. Imports are guarded so the app still
# runs even if the Anthropic package / API key aren't set up yet.
try:
    from modules.legal_guide import get_legal_answer, LEGAL_TOPICS
    from modules.summarizer import summarize_notes, save_summary_file
    from modules.triage import generate_triage, save_triage_file
    from modules.note_drafter import draft_case_note, save_case_note_file, CONTACT_TYPES as NOTE_CONTACT_TYPES
    from modules.referral import generate_referral, save_referral_file
    from modules.resource_matcher import save_resource_list_file
    AI_AVAILABLE = True
    _AI_IMPORT_ERROR = ""
except Exception as _e:
    AI_AVAILABLE = False
    _AI_IMPORT_ERROR = str(_e)
    LEGAL_TOPICS = {}
    NOTE_CONTACT_TYPES = [
        "In-person meeting", "Phone call", "Home/field visit",
        "Email/text communication", "No contact / attempted contact", "Other",
    ]

DATE_FORMAT = "%m/%d/%Y"

app = Flask(__name__)
app.secret_key = "caseassist-extended-local-dev"


def _ai_guard():
    """Return a friendly error string, or None if AI features are ready."""
    if AI_AVAILABLE:
        return None
    return (
        "AI features are unavailable. Check that the `anthropic` package is "
        f"installed and that ANTHROPIC_API_KEY is set. ({_AI_IMPORT_ERROR})"
    )


# ─────────────────────────────────────────────────────────────
# Home / dashboard
# ─────────────────────────────────────────────────────────────
@app.route("/")
def index():
    clients = load_clients()
    today = datetime.today()
    soon = today + timedelta(days=7)

    total = len(clients)
    critical = sum(
        1 for c in clients
        if "CRITICAL" in c.get("final_priority", c.get("apat_priority", ""))
    )
    high = sum(
        1 for c in clients
        if "HIGH" in c.get("final_priority", c.get("apat_priority", ""))
    )

    overdue = 0
    upcoming = 0
    for c in clients:
        follow_up = c.get("follow_up_date")
        done = c.get("follow_up_complete", False)
        if not follow_up or done:
            continue
        try:
            due = datetime.strptime(follow_up, DATE_FORMAT)
            if due < today:
                overdue += 1
            elif due <= soon:
                upcoming += 1
        except ValueError:
            continue

    return render_template(
        "index.html",
        total=total, critical=critical, high=high,
        overdue=overdue, upcoming=upcoming,
        today=today.strftime("%A, %B %d %Y"),
        clients=list(reversed(clients)),
    )


# ─────────────────────────────────────────────────────────────
# Intake wizard (Pass 1 — unchanged)
# ─────────────────────────────────────────────────────────────
INTAKE_KEY = "intake"


def _current_intake() -> dict:
    return session.get(INTAKE_KEY, {})


def _save_intake(data: dict):
    session[INTAKE_KEY] = data
    session.modified = True


def _clear_intake():
    session.pop(INTAKE_KEY, None)


@app.route("/intake", methods=["GET", "POST"])
def intake():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        if not name:
            flash("Client name is required.")
            return redirect(url_for("intake"))

        client = {
            "name":        name,
            "age":         (request.form.get("age") or "").strip(),
            "gender":      (request.form.get("gender") or "").strip(),
            "phone":       (request.form.get("phone") or "").strip(),
            "case_worker": (request.form.get("case_worker") or "").strip(),
            "agency":      (request.form.get("agency") or "").strip(),
            "date":        (request.form.get("date") or "").strip()
                            or datetime.today().strftime(DATE_FORMAT),
        }
        _save_intake(client)
        return redirect(url_for("intake_appt"))

    return render_template("intake.html", client=_current_intake())


@app.route("/intake/appt", methods=["GET", "POST"])
def intake_appt():
    client = _current_intake()
    if not client.get("name"):
        flash("Start by filling out the client's general information.")
        return redirect(url_for("intake"))

    if request.method == "POST":
        appt = build_appt_from_form(request.form)
        suggested, reason = suggest_pathway(appt)
        appt["suggested_pathway"] = suggested
        appt["suggestion_reason"] = reason
        client["appt"] = appt
        _save_intake(client)
        return redirect(url_for("intake_pathway"))

    return render_template(
        "intake_appt.html",
        engagement_questions=APPT_ENGAGEMENT_QUESTIONS,
        conditions=APPT_CONDITIONS,
        appt=client.get("appt", {}),
    )


@app.route("/intake/pathway", methods=["GET", "POST"])
def intake_pathway():
    client = _current_intake()
    appt = client.get("appt")
    if not appt:
        return redirect(url_for("intake_appt"))

    if request.method == "POST":
        pathway = (request.form.get("pathway") or "").strip()
        if pathway not in {"1", "2", "3"}:
            flash("Please pick pathway 1, 2, or 3.")
            return redirect(url_for("intake_pathway"))

        appt["recommended_pathway"] = pathway
        if pathway == "3":
            if request.form.get("reassess_later"):
                appt["reassess_later"] = True
                timeframes = {"1": "Same day", "2": "Within 72 hours",
                              "3": "At next client contact"}
                appt["reassess_timeframe"] = timeframes.get(
                    request.form.get("reassess_timeframe"),
                    "At next client contact",
                )
            else:
                appt["reassess_later"] = False
                appt["reassess_timeframe"] = None

        client["appt"] = appt
        _save_intake(client)

        if pathway == "3":
            return redirect(url_for("intake_apat"))
        return redirect(url_for("intake_plapat",
                                supported=("1" if pathway == "2" else "0")))

    return render_template(
        "intake_pathway.html",
        appt=appt,
        suggested=appt.get("suggested_pathway", "1"),
        reason=appt.get("suggestion_reason", ""),
    )


@app.route("/intake/apat", methods=["GET", "POST"])
def intake_apat():
    client = _current_intake()
    if not client.get("appt"):
        return redirect(url_for("intake_appt"))

    if request.method == "POST":
        apat, score, priority = build_apat_from_form(request.form)
        client["apat_answers"] = apat
        client["apat_score"] = score
        client["apat_priority"] = priority
        client["assessment_type"] = "APAT"
        _save_intake(client)
        return redirect(url_for("intake_cmaa"))

    return render_template("intake_apat.html", client=client)


@app.route("/intake/plapat", methods=["GET", "POST"])
def intake_plapat():
    client = _current_intake()
    if not client.get("appt"):
        return redirect(url_for("intake_appt"))

    supported = (request.args.get("supported") == "1") or (
        client.get("appt", {}).get("recommended_pathway") == "2"
    )

    if request.method == "POST":
        apat, score, priority, self_harm_flag = build_plapat_from_form(request.form)
        client["apat_answers"] = apat
        client["apat_score"] = score
        client["apat_priority"] = priority
        client["assessment_type"] = "PL-APAT"
        _save_intake(client)

        if self_harm_flag:
            flash(
                "⚠️ STAFF ALERT: the client indicated thoughts of self-harm. "
                "Please check in with the client now. If in crisis, call 988."
            )
        return redirect(url_for("intake_cmaa"))

    return render_template("intake_plapat.html", client=client, supported=supported)


@app.route("/intake/cmaa", methods=["GET", "POST"])
def intake_cmaa():
    client = _current_intake()
    if "apat_score" not in client:
        flash("Complete the assessment first.")
        return redirect(url_for("intake_appt"))

    if request.method == "POST":
        cmaa, final_priority = build_cmaa_from_form(
            request.form, client.get("apat_priority", "")
        )
        client["cmaa"] = cmaa
        client["final_priority"] = final_priority
        _save_intake(client)
        return redirect(url_for("intake_notes"))

    return render_template(
        "intake_cmaa.html",
        client=client,
        confidence_options=CMAA_CONFIDENCE,
        trajectory_options=CMAA_TRAJECTORIES,
        underrep_options=CMAA_UNDERREPRESENTED,
        risk_options=CMAA_RISK_FLAGS,
        priority_overrides=CMAA_PRIORITY_OVERRIDES,
    )


@app.route("/intake/notes", methods=["GET", "POST"])
def intake_notes():
    client = _current_intake()
    if "final_priority" not in client:
        return redirect(url_for("intake_cmaa"))

    if request.method == "POST":
        client["worker_notes"] = (request.form.get("worker_notes") or "").strip()
        save_client(client)
        name = client["name"]
        _clear_intake()
        flash(
            f"✅ Intake saved for {name} — "
            f"{client['assessment_type']} {client['apat_score']}/21 "
            f"({client['final_priority']})"
        )
        return redirect(url_for("client_profile", name=name))

    return render_template("intake_notes.html", client=client)


@app.route("/intake/cancel")
def intake_cancel():
    _clear_intake()
    flash("Intake cancelled. No record was saved.")
    return redirect(url_for("index"))


# ─────────────────────────────────────────────────────────────
# Client profiles (Pass 1)
# ─────────────────────────────────────────────────────────────
@app.route("/clients")
def client_list():
    clients = list(reversed(load_clients()))
    filter_priority = request.args.get("priority", "").upper()
    if filter_priority:
        clients = [
            c for c in clients
            if filter_priority in
               c.get("final_priority", c.get("apat_priority", "")).upper()
        ]
    return render_template(
        "client_list.html",
        clients=clients,
        filter_priority=filter_priority,
    )


@app.route("/clients/<name>")
def client_profile(name):
    client = find_client(name)
    if not client:
        flash(f"No client named '{name}' found.")
        return redirect(url_for("client_list"))
    return render_template("client_profile.html", client=client)


@app.route("/clients/<name>/edit", methods=["GET", "POST"])
def client_edit(name):
    client = find_client(name)
    if not client:
        flash(f"No client named '{name}' found.")
        return redirect(url_for("client_list"))

    if request.method == "POST":
        updates = {
            "name":         (request.form.get("name") or "").strip(),
            "age":          (request.form.get("age") or "").strip(),
            "gender":       (request.form.get("gender") or "").strip(),
            "phone":        (request.form.get("phone") or "").strip(),
            "case_worker":  (request.form.get("case_worker") or "").strip(),
            "agency":       (request.form.get("agency") or "").strip(),
            "date":         (request.form.get("date") or "").strip(),
            "worker_notes": (request.form.get("worker_notes") or "").strip(),
        }
        if not updates["name"]:
            flash("Client name is required.")
            return redirect(url_for("client_edit", name=name))

        if update_client(name, updates):
            flash(f"Updated {updates['name']}.")
            return redirect(url_for("client_profile", name=updates["name"]))
        flash(
            f"Couldn't save — the name '{updates['name']}' is already in use "
            "by another client."
        )
        return redirect(url_for("client_edit", name=name))

    return render_template("client_edit.html", client=client)


@app.route("/clients/<name>/delete", methods=["POST"])
def client_delete(name):
    if delete_client(name):
        flash(f"Deleted {name}.")
    else:
        flash(f"No client named '{name}' found.")
    return redirect(url_for("client_list"))

# ─────────────────────────────────────────────────────────────
# Client history log (Pass 1)
# ─────────────────────────────────────────────────────────────
HISTORY_CONTACT_TYPES = [
    "In-person meeting", "Phone call", "Home/field visit",
    "Email/text communication", "No contact / attempted contact", "Other",
]
STATUS_OPTIONS = ["Improving", "Stable", "Fluctuating", "Deteriorating", "Unknown"]


@app.route("/clients/<name>/history", methods=["GET", "POST"])
def client_history(name):
    clients = load_clients()
    idx = next((i for i, c in enumerate(clients) if c.get("name") == name), None)
    if idx is None:
        flash(f"No client named '{name}' found.")
        return redirect(url_for("client_list"))

    client = clients[idx]

    if request.method == "POST":
        interaction = {
            "date": (request.form.get("date") or "").strip()
                    or datetime.today().strftime(DATE_FORMAT),
            "case_worker": (request.form.get("case_worker") or "").strip(),
            "contact_type": (request.form.get("contact_type") or "Other").strip(),
            "notes": (request.form.get("notes") or "").strip(),
            "status": (request.form.get("status") or "Unknown").strip(),
            "services": (request.form.get("services") or "None recorded").strip(),
            "logged_at": datetime.today().strftime("%m/%d/%Y %H:%M"),
        }
        client.setdefault("interaction_history", []).append(interaction)
        clients[idx] = client
        save_clients(clients)
        flash(f"Interaction logged for {name}.")
        return redirect(url_for("client_history", name=name))

    return render_template(
        "client_history.html",
        client=client,
        history=client.get("interaction_history", []),
        contact_types=HISTORY_CONTACT_TYPES,
        status_options=STATUS_OPTIONS,
    )


# ─────────────────────────────────────────────────────────────
# 4. Find Resources  (menu item 4)
# ─────────────────────────────────────────────────────────────
@app.route("/resources", methods=["GET", "POST"])
def resources():
    """Pick a client, then see matching resources ranked by score."""
    all_clients = load_clients()
    selected = request.args.get("name") or (request.form.get("name") if request.method == "POST" else None)

    client = find_client(selected) if selected else None
    ranked = []
    if client:
        ranked = match_resources_ranked(client.get("apat_answers", {}))
    return render_template(
        "resources.html",
        all_clients=all_clients,
        client=client,
        ranked=ranked,
    )


@app.route("/resources/<name>/save", methods=["POST"])
def save_resources_txt(name):
    client = find_client(name)
    if not client:
        abort(404)
    matches = match_resources(client.get("apat_answers", {}))
    path = save_resource_list_file(
        client_name=client["name"],
        apat_score=client.get("apat_score", 0),
        apat_priority=client.get("final_priority", client.get("apat_priority", "")),
        matches=matches,
    )
    return send_file(os.path.abspath(path), as_attachment=True,
                     download_name=os.path.basename(path))


# ─────────────────────────────────────────────────────────────
# 5. Summarize Case Notes  (menu item 5)
# ─────────────────────────────────────────────────────────────
@app.route("/summarize", methods=["GET", "POST"])
def summarize():
    all_clients = load_clients()
    selected_name = request.values.get("name", "")
    client = find_client(selected_name) if selected_name else None
    notes = (request.values.get("notes") or
             (client.get("worker_notes", "") if client else ""))
    summary = None
    error = _ai_guard()

    if request.method == "POST" and not error:
        notes = (request.form.get("notes") or "").strip()
        if not notes:
            error = "Please enter some case notes before generating a summary."
        else:
            try:
                summary = summarize_notes(client, notes)
            except Exception as e:
                error = f"Failed to generate summary: {e}"

    return render_template(
        "summarize.html",
        all_clients=all_clients,
        client=client,
        notes=notes,
        summary=summary,
        error=error,
    )


@app.route("/summarize/save", methods=["POST"])
def save_summary_txt():
    summary = (request.form.get("summary") or "").strip()
    if not summary:
        flash("Nothing to save — generate a summary first.")
        return redirect(url_for("summarize"))

    client_name = (request.form.get("client_name") or "").strip()
    client = find_client(client_name) if client_name else None

    if AI_AVAILABLE and client:
        path = save_summary_file(client, summary)
    else:
        safe = (client_name or "manual_entry").replace(" ", "_")
        path = export_to_text(f"summary_{safe}.txt", summary)

    return send_file(os.path.abspath(path), as_attachment=True,
                     download_name=os.path.basename(path))


# ─────────────────────────────────────────────────────────────
# 6. Legal Quick Guide  (menu item 6)
# ─────────────────────────────────────────────────────────────
@app.route("/legal_guide", methods=["GET", "POST"])
def legal_guide():
    answer = None
    error = _ai_guard()
    question = ""

    if request.method == "POST" and not error:
        topic_key = (request.form.get("topic") or "").strip()
        custom = (request.form.get("custom_question") or "").strip()
        if topic_key and topic_key in LEGAL_TOPICS:
            question = LEGAL_TOPICS[topic_key]
        elif custom:
            question = custom
        else:
            error = "Please pick a topic or enter a custom question."

        if question and not error:
            try:
                answer = get_legal_answer(question)
            except Exception as e:
                error = f"Failed to look up legal info: {e}"

    return render_template(
        "legal_guide.html",
        topics=LEGAL_TOPICS,
        question=question,
        answer=answer,
        error=error,
    )


@app.route("/legal_guide/save", methods=["POST"])
def save_legal_txt():
    question = (request.form.get("question") or "").strip()
    answer = (request.form.get("answer") or "").strip()
    if not question or not answer:
        flash("Nothing to save — generate an answer first.")
        return redirect(url_for("legal_guide"))

    safe = question[:30].replace(" ", "_").replace("/", "_")
    path = export_to_text(f"legal_{safe}.txt",
                          f"Legal Topic: {question}\n\n{answer}")
    return send_file(os.path.abspath(path), as_attachment=True,
                     download_name=os.path.basename(path))


# ─────────────────────────────────────────────────────────────
# 8. Urgency Triage  (menu item 8)
# ─────────────────────────────────────────────────────────────
@app.route("/triage", methods=["GET", "POST"])
def triage():
    all_clients = load_clients()
    selected_name = request.values.get("name", "")
    client = find_client(selected_name) if selected_name else None
    report = None
    error = _ai_guard()

    if request.method == "POST" and not error:
        if not client:
            error = "Pick a client first."
        else:
            try:
                report = generate_triage(client)
            except Exception as e:
                error = f"Failed to generate triage report: {e}"

    return render_template(
        "triage.html",
        all_clients=all_clients,
        client=client,
        report=report,
        error=error,
    )


@app.route("/triage/<name>/save", methods=["POST"])
def save_triage_txt(name):
    client = find_client(name)
    if not client:
        abort(404)
    report = (request.form.get("report") or "").strip()
    if not report:
        flash("Nothing to save — generate a triage report first.")
        return redirect(url_for("triage", name=name))
    path = save_triage_file(client, report)
    return send_file(os.path.abspath(path), as_attachment=True,
                     download_name=os.path.basename(path))


# ─────────────────────────────────────────────────────────────
# 9. Draft a Case Note  (menu item 9)
# ─────────────────────────────────────────────────────────────
@app.route("/note_drafter", methods=["GET", "POST"])
def note_drafter():
    all_clients = load_clients()
    selected_name = request.values.get("name", "")
    client = find_client(selected_name) if selected_name else None

    form_values = {
        "worker":       request.values.get("worker", ""),
        "date":         request.values.get("date", datetime.today().strftime(DATE_FORMAT)),
        "contact_type": request.values.get("contact_type", NOTE_CONTACT_TYPES[0]),
        "description":  request.values.get("description", ""),
    }
    note = None
    error = _ai_guard()

    if request.method == "POST" and not error:
        if not form_values["description"].strip():
            error = "Please describe what happened before drafting a note."
        else:
            try:
                note = draft_case_note(
                    client,
                    form_values["worker"],
                    form_values["date"],
                    form_values["contact_type"],
                    form_values["description"],
                )
            except Exception as e:
                error = f"Failed to draft case note: {e}"

    return render_template(
        "note_drafter.html",
        all_clients=all_clients,
        client=client,
        form=form_values,
        contact_types=NOTE_CONTACT_TYPES,
        note=note,
        error=error,
    )


@app.route("/note_drafter/save", methods=["POST"])
def save_note_txt():
    note = (request.form.get("note") or "").strip()
    if not note:
        flash("Nothing to save — draft a note first.")
        return redirect(url_for("note_drafter"))

    client_name = (request.form.get("client_name") or "").strip()
    date = (request.form.get("date") or datetime.today().strftime(DATE_FORMAT)).strip()
    client = find_client(client_name) if client_name else None
    path = save_case_note_file(client, date, note)
    return send_file(os.path.abspath(path), as_attachment=True,
                     download_name=os.path.basename(path))


# ─────────────────────────────────────────────────────────────
# 10. Generate Referral Letter  (menu item 10)
# ─────────────────────────────────────────────────────────────
@app.route("/referral", methods=["GET", "POST"])
def referral():
    from utils.resource_loader import load_resources

    all_clients = load_clients()
    all_resources = load_resources()

    selected_client = request.values.get("client_name", "")
    selected_resource = request.values.get("resource_name", "")
    client = find_client(selected_client) if selected_client else None
    resource = next(
        (r for r in all_resources if r.get("name") == selected_resource), None
    )

    form_values = {
        "worker":       request.values.get("worker", ""),
        "agency":       request.values.get("agency", client.get("agency", "") if client else ""),
        "worker_phone": request.values.get("worker_phone", ""),
    }
    letter = None
    error = _ai_guard()

    if request.method == "POST" and not error:
        if not client or not resource:
            error = "Pick both a client and a resource."
        else:
            try:
                letter = generate_referral(
                    client, resource,
                    form_values["worker"],
                    form_values["agency"],
                    form_values["worker_phone"],
                )
            except Exception as e:
                error = f"Failed to generate referral letter: {e}"

    return render_template(
        "referral.html",
        all_clients=all_clients,
        all_resources=all_resources,
        client=client,
        resource=resource,
        form=form_values,
        letter=letter,
        error=error,
    )


@app.route("/referral/save", methods=["POST"])
def save_referral_txt():
    from utils.resource_loader import load_resources
    letter = (request.form.get("letter") or "").strip()
    client_name = (request.form.get("client_name") or "").strip()
    resource_name = (request.form.get("resource_name") or "").strip()
    if not letter or not client_name or not resource_name:
        flash("Nothing to save — generate a letter first.")
        return redirect(url_for("referral"))

    client = find_client(client_name) or {"name": client_name}
    resource = next(
        (r for r in load_resources() if r.get("name") == resource_name),
        {"name": resource_name},
    )
    path = save_referral_file(client, resource, letter)
    return send_file(os.path.abspath(path), as_attachment=True,
                     download_name=os.path.basename(path))

# ─────────────────────────────────────────────────────────────
# 7. Follow-Up Reminders  (menu item 7)
# ─────────────────────────────────────────────────────────────
@app.route("/reminders")
def reminders():
    return render_template(
        "reminders.html",
        buckets=categorize_reminders(),
        all_clients=load_clients(),
    )


@app.route("/reminders/set", methods=["POST"])
def reminders_set():
    name = (request.form.get("name") or "").strip()
    date_str = (request.form.get("date") or "").strip()
    note = (request.form.get("note") or "").strip()

    if not name or not date_str:
        flash("Both a client and a date are required.")
    elif not set_follow_up(name, date_str, note):
        flash("Couldn't set follow-up. Check the date format (MM/DD/YYYY) and client name.")
    else:
        flash(f"Follow-up set for {name} on {date_str}.")
    return redirect(url_for("reminders"))


@app.route("/reminders/<name>/complete", methods=["POST"])
def reminders_complete(name):
    if mark_complete(name):
        flash(f"Follow-up marked complete for {name}.")
    else:
        flash(f"No pending follow-up found for {name}.")
    return redirect(url_for("reminders"))


@app.route("/reminders/<name>/clear", methods=["POST"])
def reminders_clear(name):
    if clear_follow_up(name):
        flash(f"Follow-up cleared for {name}.")
    else:
        flash(f"No follow-up info to clear for {name}.")
    return redirect(url_for("reminders"))


# ─────────────────────────────────────────────────────────────
# 11. Manage Resources  (menu item 11)
# ─────────────────────────────────────────────────────────────
@app.route("/resource_manager")
def resource_manager():
    return render_template(
        "resource_manager.html",
        grouped=group_resources_by_category(),
        categories=RESOURCE_CATEGORIES,
    )
@app.route("/resource_manager/add", methods=["POST"])
def resource_manager_add():
    ok, msg = add_resource_from_form(request.form)
    flash(msg)
    return redirect(url_for("resource_manager"))

@app.route("/resource_manager/edit/<name>", methods=["GET", "POST"])
def resource_edit(name):
    resource = find_resource_record(name)
    if not resource:
        flash(f"No resource named '{name}' found.")
        return redirect(url_for("resource_manager"))

    if request.method == "POST":
        ok, msg = update_resource_from_form(name, request.form)
        flash(msg)
        if ok:
            return redirect(url_for("resource_manager"))
        return redirect(url_for("resource_edit", name=name))

    return render_template(
        "resource_edit.html",
        resource=resource,
        categories=RESOURCE_CATEGORIES,
        tags_joined=_joined_tags(resource),
    )

@app.route("/resource_manager/remove", methods=["POST"])
def resource_manager_remove():
    name = (request.form.get("name") or "").strip()
    if not name:
        flash("No resource selected.")
    else:
        ok, msg = remove_resource_record(name)
        flash(msg)
    return redirect(url_for("resource_manager"))


# ─────────────────────────────────────────────────────────────
# 12. Statistics  (menu item 12)
# ─────────────────────────────────────────────────────────────
@app.route("/statistics")
def statistics():
    return render_template("statistics.html", stats=compute_statistics())


@app.route("/statistics/save", methods=["POST"])
def statistics_save():
    path = export_statistics_file(compute_statistics())
    return send_file(os.path.abspath(path), as_attachment=True,
                     download_name=os.path.basename(path))

# ─────────────────────────────────────────────────────────────
# Settings  (cog in nav bar)
# ─────────────────────────────────────────────────────────────
@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        new_values = {"ANTHROPIC_MODEL": (request.form.get("ANTHROPIC_MODEL") or "").strip()}
        # Only overwrite the API key if the user typed something.
        pasted_key = (request.form.get("ANTHROPIC_API_KEY") or "").strip()
        if pasted_key:
            new_values["ANTHROPIC_API_KEY"] = pasted_key

        ok, msg = save_settings(new_values)
        flash(msg)
        return redirect(url_for("settings"))

    current = load_settings()
    return render_template(
        "settings.html",
        settings=current,
        masked_key=mask_key(current.get("ANTHROPIC_API_KEY", "")),
        default_model=DEFAULT_MODEL,
    )


# ─────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────
def _open_browser():
    webbrowser.open_new("http://127.0.0.1:5000/")


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1.2, _open_browser).start()
    app.run(host="127.0.0.1", port=5000, debug=True)
