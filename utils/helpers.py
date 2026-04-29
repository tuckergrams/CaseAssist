# utils/helpers.py

import json
import os

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CLIENTS_FILE = os.path.join(PROJECT_ROOT, "data", "clients.json")
OUTPUTS_DIR  = os.path.join(PROJECT_ROOT, "outputs")

def load_clients():
    """Loads all saved client records from the JSON file."""
    if not os.path.exists(CLIENTS_FILE):
        return []
    with open(CLIENTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_clients(clients):
    """Saves the full client list back to the JSON file."""
    os.makedirs(os.path.dirname(CLIENTS_FILE), exist_ok=True)
    with open(CLIENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(clients, f, indent=4)

def save_client(client):
    """Appends a single client record to the clients JSON file."""
    clients = load_clients()
    clients.append(client)
    save_clients(clients)
    print("\n💾 Client record saved.")


def find_client(name):
    """Return the first client dict whose 'name' matches, or None."""
    for c in load_clients():
        if c.get("name") == name:
            return c
    return None


def delete_client(name) -> bool:
    """Remove all client records with the given name. Returns True if any were deleted."""
    clients = load_clients()
    new_list = [c for c in clients if c.get("name") != name]
    if len(new_list) == len(clients):
        return False
    save_clients(new_list)
    return True


def update_client(original_name: str, updates: dict) -> bool:
    """
    Find the client by their current name and merge ``updates`` into their record.
    If ``updates['name']`` differs from ``original_name``, the client is renamed
    (unless the new name is already taken, in which case the update is refused).
    Returns True on success, False otherwise.
    """
    clients = load_clients()
    new_name = (updates.get("name") or original_name).strip()

    # Reject rename collisions
    if new_name != original_name and any(c.get("name") == new_name for c in clients):
        return False

    hit = False
    for c in clients:
        if c.get("name") == original_name:
            c.update(updates)
            c["name"] = new_name
            hit = True
    if hit:
        save_clients(clients)
    return hit


def print_divider():
    """Prints a simple divider line for formatting."""
    print("-" * 40)


def press_enter_to_continue():
    """Pauses execution until the user presses Enter."""
    input("\nPress Enter to return to the main menu...")


def export_to_text(filename, content):
    """
    Saves any string content to a .txt file in the outputs folder.
    Creates the outputs folder if it doesn't exist.
    Returns the absolute path of the written file.
    """
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUTS_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"\n💾 Saved to {filepath}")
    return filepath

def format_client_header(client):
    """Returns a formatted string header for a client record."""
    return (
        f"Client:      {client.get('name', 'Unknown')}\n"
        f"Age:         {client.get('age', 'N/A')}\n"
        f"Gender:      {client.get('gender', 'N/A')}\n"
        f"Case Worker: {client.get('case_worker', 'N/A')}\n"
        f"Date:        {client.get('date', 'N/A')}\n"
        f"APAT Score:  {client.get('apat_score', 'N/A')}/21\n"
        f"Priority:    {client.get('apat_priority', 'N/A')}\n"
    )