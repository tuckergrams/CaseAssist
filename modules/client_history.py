# modules/client_history.py

from utils.helpers import load_clients, save_clients, print_divider, press_enter_to_continue, export_to_text
from datetime import datetime

DATE_FORMAT = "%m/%d/%Y"

def run():
    while True:
        print("\n" + "="*40)
        print("       CLIENT HISTORY LOG")
        print("="*40)
        print("1. Add interaction to client history")
        print("2. View client interaction history")
        print("3. Back to main menu")
        print_divider()

        choice = input("Select an option: ").strip()

        if choice == "1":
            add_interaction()
        elif choice == "2":
            view_history()
        elif choice == "3":
            break
        else:
            print("\n[!] Invalid option. Please enter 1-3.")

def search_client():
    """Search for an existing client by name."""
    clients = load_clients()

    if not clients:
        print("\n[!] No clients on file.")
        return None

    search = input("\nSearch client by name: ").strip().lower()
    matches = [c for c in clients if search in c.get("name", "").lower()]

    if not matches:
        print(f"\n[!] No clients found matching '{search}'.")
        return None, None

    if len(matches) == 1:
        return matches[0], clients.index(matches[0])

    print(f"\nFound {len(matches)} matches:\n")
    for i, c in enumerate(matches, 1):
        priority = c.get("final_priority", c.get("apat_priority", "N/A"))
        print(f"  {i}. {c.get('name')} — {c.get('date', 'N/A')} — {priority}")

    try:
        choice = int(input("\nSelect client number: ").strip()) - 1
        selected = matches[choice]
        return selected, clients.index(selected)
    except (ValueError, IndexError):
        print("\n[!] Invalid selection.")
        return None, None

def add_interaction():
    """Adds a new interaction entry to a client's history log."""
    clients = load_clients()
    client, idx = search_client()

    if client is None:
        press_enter_to_continue()
        return

    print(f"\n--- Adding Interaction for {client.get('name')} ---")

    today    = datetime.today().strftime(DATE_FORMAT)
    worker   = input(f"Case worker name: ").strip()
    date_str = input(f"Date of interaction (MM/DD/YYYY) [default: {today}]: ").strip()
    if not date_str:
        date_str = today

    # Type of contact
    print("\nType of contact:")
    print("  1. In-person meeting")
    print("  2. Phone call")
    print("  3. Home/field visit")
    print("  4. Email/text communication")
    print("  5. No contact / attempted contact")
    print("  6. Other")

    contact_map = {
        "1": "In-person meeting",
        "2": "Phone call",
        "3": "Home/field visit",
        "4": "Email/text communication",
        "5": "No contact / attempted contact",
        "6": "Other"
    }
    while True:
        contact_choice = input("Select (1-6): ").strip()
        if contact_choice in contact_map:
            contact_type = contact_map[contact_choice]
            break
        print("[!] Please enter 1-6.")

    # Interaction notes
    print("\nEnter interaction notes (press Enter twice when done):\n")
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    notes = " ".join(lines)

    # Status update
    print("\nClient status at this interaction:")
    print("  1. Improving")
    print("  2. Stable")
    print("  3. Fluctuating")
    print("  4. Deteriorating")
    print("  5. Unknown")

    status_map = {
        "1": "Improving",
        "2": "Stable",
        "3": "Fluctuating",
        "4": "Deteriorating",
        "5": "Unknown"
    }
    while True:
        status_choice = input("Select (1-5): ").strip()
        if status_choice in status_map:
            status = status_map[status_choice]
            break
        print("[!] Please enter 1-5.")

    # Services provided
    print("\nServices provided during this interaction")
    print("(e.g. referral to food bank, ID assistance, shelter placement)")
    print("Press Enter twice when done:\n")
    service_lines = []
    while True:
        line = input()
        if line == "":
            break
        service_lines.append(line)
    services = " ".join(service_lines) if service_lines else "None recorded"

    # Build the interaction entry
    interaction = {
        "date":         date_str,
        "case_worker":  worker,
        "contact_type": contact_type,
        "notes":        notes,
        "status":       status,
        "services":     services,
        "logged_at":    datetime.today().strftime("%m/%d/%Y %H:%M")
    }

    # Append to client's history
    if "interaction_history" not in clients[idx]:
        clients[idx]["interaction_history"] = []
    clients[idx]["interaction_history"].append(interaction)

    save_clients(clients)
    print(f"\n✅ Interaction logged for {client.get('name')} on {date_str}.")
    press_enter_to_continue()

def view_history():
    """Displays full interaction history for a client."""
    client, _ = search_client()

    if client is None:
        press_enter_to_continue()
        return

    history = client.get("interaction_history", [])
    name    = client.get("name", "Unknown")

    print(f"\n{'='*40}")
    print(f"  INTERACTION HISTORY: {name}")
    print(f"  Initial Intake: {client.get('date', 'N/A')}")
    print(f"  Priority:       {client.get('final_priority', client.get('apat_priority', 'N/A'))}")
    print(f"{'='*40}")

    if not history:
        print("\n  No interactions logged yet beyond initial intake.")
    else:
        print(f"\n  {len(history)} interaction(s) on record:\n")
        for i, entry in enumerate(history, 1):
            print(f"  {'─'*38}")
            print(f"  [{i}] {entry.get('date')} — {entry.get('contact_type')}")
            print(f"  Worker:   {entry.get('case_worker', 'N/A')}")
            print(f"  Status:   {entry.get('status', 'N/A')}")
            print(f"  Notes:    {entry.get('notes', 'None')}")
            print(f"  Services: {entry.get('services', 'None')}")
            print(f"  Logged:   {entry.get('logged_at', 'N/A')}")

    print(f"\n{'='*40}")

    # Export option
    export = input("\nExport history to text file? (yes/no): ").strip().lower()
    if export in ["yes", "y"]:
        export_history(client, history)

    press_enter_to_continue()

def export_history(client, history):
    """Exports client interaction history to a text file."""
    name     = client.get("name", "unknown").replace(" ", "_")
    date     = client.get("date", "undated").replace("/", "-")
    filename = f"history_{name}_{date}.txt"

    lines = [
        f"INTERACTION HISTORY: {client.get('name', 'N/A')}",
        "="*40,
        f"Intake Date:    {client.get('date', 'N/A')}",
        f"Case Worker:    {client.get('case_worker', 'N/A')}",
        f"APAT Score:     {client.get('apat_score', 'N/A')}/21",
        f"Final Priority: {client.get('final_priority', client.get('apat_priority', 'N/A'))}",
        "",
        f"INTERACTIONS ({len(history)} total)",
        "="*40,
    ]

    for i, entry in enumerate(history, 1):
        lines += [
            f"\n[{i}] {entry.get('date')} — {entry.get('contact_type')}",
            f"Worker:   {entry.get('case_worker', 'N/A')}",
            f"Status:   {entry.get('status', 'N/A')}",
            f"Notes:    {entry.get('notes', 'None')}",
            f"Services: {entry.get('services', 'None')}",
            f"Logged:   {entry.get('logged_at', 'N/A')}",
        ]

    export_to_text(filename, "\n".join(lines))