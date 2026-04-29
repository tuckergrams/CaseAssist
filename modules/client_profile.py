# modules/client_profile.py

from utils.helpers import load_clients, print_divider, press_enter_to_continue, export_to_text

def run():
    while True:
        print("\n" + "="*40)
        print("       CLIENT PROFILE VIEWER")
        print("="*40)
        print("1. Search by name")
        print("2. View all clients")
        print("3. View critical priority clients")
        print("4. Back to main menu")
        print_divider()

        choice = input("Select an option: ").strip()

        if choice == "1":
            search_client()
        elif choice == "2":
            list_all_clients()
        elif choice == "3":
            list_by_priority("CRITICAL")
        elif choice == "4":
            break
        else:
            print("\n[!] Invalid option. Please enter 1-4.")

def search_client():
    """Search for a client by name and display their full profile."""
    clients = load_clients()

    if not clients:
        print("\n[!] No clients on file.")
        press_enter_to_continue()
        return

    search = input("\nSearch by name: ").strip().lower()
    matches = [c for c in clients if search in c.get("name", "").lower()]

    if not matches:
        print(f"\n[!] No clients found matching '{search}'.")
        press_enter_to_continue()
        return

    if len(matches) == 1:
        display_profile(matches[0])
        return

    print(f"\nFound {len(matches)} matches:\n")
    for i, c in enumerate(matches, 1):
        priority = c.get("final_priority", c.get("apat_priority", "N/A"))
        print(f"  {i}. {c.get('name')} — {c.get('date', 'N/A')} — {priority}")

    try:
        choice = int(input("\nSelect client number: ").strip()) - 1
        display_profile(matches[choice])
    except (ValueError, IndexError):
        print("\n[!] Invalid selection.")
        press_enter_to_continue()

def list_all_clients():
    """Lists all clients with a brief summary."""
    clients = load_clients()

    if not clients:
        print("\n[!] No clients on file.")
        press_enter_to_continue()
        return

    print(f"\n{'='*40}")
    print(f"  ALL CLIENTS ({len(clients)} total)")
    print(f"{'='*40}")

    for i, c in enumerate(clients, 1):
        priority = c.get("final_priority", c.get("apat_priority", "N/A"))
        follow_up = c.get("follow_up_date", "Not set")
        complete  = "✅" if c.get("follow_up_complete") else "⏳" if c.get("follow_up_date") else "—"
        print(f"\n  {i}. {c.get('name', 'Unknown')}")
        print(f"     Priority:  {priority}")
        print(f"     Score:     {c.get('apat_score', 'N/A')}/21")
        print(f"     Date:      {c.get('date', 'N/A')}")
        print(f"     Worker:    {c.get('case_worker', 'N/A')}")
        print(f"     Follow-up: {follow_up} {complete}")

    print_divider()
    choice = input("\nEnter a number to view full profile, or Enter to go back: ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(clients):
            display_profile(clients[idx])

def list_by_priority(priority_level):
    """Lists all clients matching a given priority level."""
    clients = load_clients()
    matches = [
        c for c in clients
        if priority_level in c.get("final_priority", c.get("apat_priority", ""))
    ]

    if not matches:
        print(f"\n[!] No {priority_level} priority clients found.")
        press_enter_to_continue()
        return

    print(f"\n{'='*40}")
    print(f"  {priority_level} PRIORITY CLIENTS ({len(matches)} total)")
    print(f"{'='*40}")

    for i, c in enumerate(matches, 1):
        print(f"\n  {i}. {c.get('name', 'Unknown')}")
        print(f"     Score:   {c.get('apat_score', 'N/A')}/21")
        print(f"     Date:    {c.get('date', 'N/A')}")
        print(f"     Worker:  {c.get('case_worker', 'N/A')}")

    print_divider()
    choice = input("\nEnter a number to view full profile, or Enter to go back: ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(matches):
            display_profile(matches[idx])

def display_profile(client):
    """Displays a client's complete record."""
    apat   = client.get("apat_answers", {})
    cmaa   = client.get("cmaa", {})
    appt   = client.get("appt", {})

    print("\n" + "="*40)
    print("       FULL CLIENT PROFILE")
    print("="*40)

    # General info
    print("\n📋 GENERAL INFORMATION")
    print_divider()
    print(f"  Name:           {client.get('name', 'N/A')}")
    print(f"  Age:            {client.get('age', 'N/A')}")
    print(f"  Gender:         {client.get('gender', 'N/A')}")
    print(f"  Phone:          {client.get('phone', 'N/A')}")
    print(f"  Case Worker:    {client.get('case_worker', 'N/A')}")
    print(f"  Agency:         {client.get('agency', 'N/A')}")
    print(f"  Intake Date:    {client.get('date', 'N/A')}")

    # Assessment results
    print("\n📊 ASSESSMENT RESULTS")
    print_divider()
    print(f"  Assessment Type: {client.get('assessment_type', 'N/A')}")
    print(f"  APAT Score:      {client.get('apat_score', 'N/A')}/21")
    print(f"  APAT Priority:   {client.get('apat_priority', 'N/A')}")
    print(f"  Final Priority:  {client.get('final_priority', 'N/A')}")

    # APPT pathway
    if appt:
        print(f"\n🔀 APPT PATHWAY")
        print_divider()
        print(f"  Pathway Selected: {appt.get('recommended_pathway', 'N/A')}")
        if appt.get('reassess_later'):
            print(f"  Reassess:         {appt.get('reassess_timeframe', 'N/A')}")

    # Key APAT flags
    print("\n⚑  KEY RISK FLAGS")
    print_divider()
    flags = {
        "Sleeps outdoors":     apat.get("sleeps_outdoors"),
        "Has children":        apat.get("has_children"),
        "Pregnant":            apat.get("pregnant"),
        "Senior (50+)":        apat.get("senior"),
        "Mental health":       apat.get("mental_health"),
        "Substance use":       apat.get("substance_use"),
        "Violence/safety":     apat.get("violence"),
        "Self-harm ideation":  apat.get("self_harm_ideation"),
        "End-stage disease":   apat.get("end_stage_disease"),
        "ADL impairment":      apat.get("adl_issues"),
        "Criminal history":    apat.get("criminal_history"),
        "No ID":               apat.get("no_id"),
    }
    for label, value in flags.items():
        if value:
            print(f"  ⚠️  {label}")

    # CMAA summary
    if cmaa:
        print("\n📝 CASE MANAGER ADDENDUM (CMAA)")
        print_divider()
        print(f"  Data Confidence:  {cmaa.get('data_confidence', 'N/A')}")
        print(f"  Trajectory:       {cmaa.get('client_trajectory', 'N/A')}")
        if cmaa.get("risk_flags"):
            print(f"  Risk Flags:")
            for flag in cmaa["risk_flags"]:
                print(f"    • {flag}")
        if cmaa.get("override_recommended"):
            print(f"  ⚠️  Priority Escalated: {cmaa.get('override_priority', 'N/A')}")
            print(f"  Reason: {cmaa.get('justification', 'N/A')}")

    # Follow-up status
    print("\n📅 FOLLOW-UP STATUS")
    print_divider()
    follow_up = client.get("follow_up_date")
    if follow_up:
        complete = client.get("follow_up_complete", False)
        status   = "✅ Completed" if complete else "⏳ Pending"
        print(f"  Follow-up Date: {follow_up} — {status}")
        if client.get("follow_up_note"):
            print(f"  Note: {client.get('follow_up_note')}")
    else:
        print("  No follow-up date set.")

    # Worker notes
    if client.get("worker_notes"):
        print("\n📓 WORKER NOTES")
        print_divider()
        print(f"  {client.get('worker_notes')}")

    # Additional notes (PL-APAT Q23)
    if apat.get("additional_notes"):
        print("\n💬 CLIENT'S OWN WORDS (PL-APAT Q23)")
        print_divider()
        print(f"  {apat.get('additional_notes')}")

    print("\n" + "="*40)

    # Actions
    print("\nWhat would you like to do?")
    print("  [A] Export full profile to text file")
    print("  [B] Run urgency triage on this client")
    print("  [C] Set a follow-up reminder")
    print("  [D] Return to menu")

    action = input("\nSelect (A/B/C/D): ").strip().upper()

    if action == "A":
        export_profile(client)
    elif action == "B":
        from modules import triage
        triage.analyze(client)
    elif action == "C":
        set_followup_from_profile(client)

    press_enter_to_continue()

def export_profile(client):
    """Exports the full client profile to a text file."""
    name = client.get("name", "unknown").replace(" ", "_")
    date = client.get("date", "undated").replace("/", "-")
    filename = f"profile_{name}_{date}.txt"

    apat = client.get("apat_answers", {})
    cmaa = client.get("cmaa", {})

    content = f"""FULL CLIENT PROFILE
{'='*40}
Name:           {client.get('name', 'N/A')}
Age:            {client.get('age', 'N/A')}
Gender:         {client.get('gender', 'N/A')}
Phone:          {client.get('phone', 'N/A')}
Case Worker:    {client.get('case_worker', 'N/A')}
Agency:         {client.get('agency', 'N/A')}
Intake Date:    {client.get('date', 'N/A')}

ASSESSMENT RESULTS
{'='*40}
Assessment Type: {client.get('assessment_type', 'N/A')}
APAT Score:      {client.get('apat_score', 'N/A')}/21
APAT Priority:   {client.get('apat_priority', 'N/A')}
Final Priority:  {client.get('final_priority', 'N/A')}

CMAA SUMMARY
{'='*40}
Data Confidence:  {cmaa.get('data_confidence', 'N/A')}
Trajectory:       {cmaa.get('client_trajectory', 'N/A')}
Risk Flags:       {', '.join(cmaa.get('risk_flags', [])) or 'None'}
Priority Override: {'Yes — ' + cmaa.get('override_priority', '') if cmaa.get('override_recommended') else 'No'}
Justification:    {cmaa.get('justification', 'N/A')}

WORKER NOTES
{'='*40}
{client.get('worker_notes', 'None provided')}

CLIENT ADDITIONAL NOTES
{'='*40}
{apat.get('additional_notes', 'None provided')}

FOLLOW-UP
{'='*40}
Follow-up Date:   {client.get('follow_up_date', 'Not set')}
Status:           {'Completed' if client.get('follow_up_complete') else 'Pending'}
Note:             {client.get('follow_up_note', 'None')}
"""
    export_to_text(filename, content)

def set_followup_from_profile(client):
    """Sets a follow-up date directly from the profile viewer."""
    from utils.helpers import load_clients, save_clients
    from datetime import datetime

    DATE_FORMAT = "%m/%d/%Y"
    date_str = input("\nEnter follow-up date (MM/DD/YYYY): ").strip()
    try:
        datetime.strptime(date_str, DATE_FORMAT)
    except ValueError:
        print("\n[!] Invalid date format.")
        return

    note = input("Add a note (or press Enter to skip): ").strip()

    clients = load_clients()
    for c in clients:
        if c.get("name") == client.get("name") and c.get("date") == client.get("date"):
            c["follow_up_date"]     = date_str
            c["follow_up_complete"] = False
            if note:
                c["follow_up_note"] = note

    save_clients(clients)
    print(f"\n✅ Follow-up set for {client.get('name')} on {date_str}.")