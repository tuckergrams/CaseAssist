# modules/statistics.py
# Pure helpers for the Statistics web page.

from datetime import datetime

from utils.helpers import load_clients, export_to_text

DATE_FORMAT = "%m/%d/%Y"

BARRIER_KEYS = [
    ("Mental health",      "mental_health"),
    ("Substance use",      "substance_use"),
    ("Criminal history",   "criminal_history"),
    ("No HS diploma",      "no_hs_diploma"),
    ("Foster care",        "foster_care"),
    ("Juvenile justice",   "juvenile_justice"),
    ("Has children",       "has_children"),
    ("Senior (50+)",       "senior"),
    ("End-stage disease",  "end_stage_disease"),
    ("Violence/safety",    "violence"),
    ("Self-harm ideation", "self_harm_ideation"),
]


def compute_statistics() -> dict:
    clients = load_clients()
    today = datetime.today()

    total = len(clients)
    scores = [c.get("apat_score", 0) for c in clients if c.get("apat_score") is not None]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    # Priority breakdown
    priority_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "Unknown": 0}
    for c in clients:
        p = c.get("final_priority", c.get("apat_priority", ""))
        matched = False
        for key in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
            if key in p:
                priority_counts[key] += 1
                matched = True
                break
        if not matched:
            priority_counts["Unknown"] += 1

    # Assessment type
    apat_count    = sum(1 for c in clients if c.get("assessment_type") == "APAT")
    pl_apat_count = sum(1 for c in clients if c.get("assessment_type") == "PL-APAT")

    # Follow-up status
    overdue = upcoming = complete = 0
    for c in clients:
        follow_up = c.get("follow_up_date")
        if not follow_up:
            continue
        if c.get("follow_up_complete"):
            complete += 1
            continue
        try:
            due = datetime.strptime(follow_up, DATE_FORMAT)
            if due < today:
                overdue += 1
            else:
                upcoming += 1
        except ValueError:
            continue

    # Barriers
    barrier_counts = {label: 0 for label, _ in BARRIER_KEYS}
    for c in clients:
        apat = c.get("apat_answers", {})
        for label, key in BARRIER_KEYS:
            if apat.get(key):
                barrier_counts[label] += 1
    sorted_barriers = sorted(barrier_counts.items(), key=lambda x: x[1], reverse=True)

    # CMAA trajectories
    trajectory_counts = {}
    for c in clients:
        traj = c.get("cmaa", {}).get("client_trajectory")
        if traj:
            trajectory_counts[traj] = trajectory_counts.get(traj, 0) + 1
    sorted_trajectories = sorted(trajectory_counts.items(), key=lambda x: x[1], reverse=True)

    return {
        "today":               today,
        "total":               total,
        "avg_score":           avg_score,
        "apat_count":          apat_count,
        "pl_apat_count":       pl_apat_count,
        "priority_counts":     priority_counts,
        "overdue":             overdue,
        "upcoming":            upcoming,
        "complete":            complete,
        "sorted_barriers":     sorted_barriers,
        "sorted_trajectories": sorted_trajectories,
    }


def export_statistics_file(stats: dict) -> str:
    today = stats["today"]
    filename = f"statistics_{today.strftime('%m-%d-%Y')}.txt"

    lines = [
        "CASEASSIST STATISTICS REPORT",
        "=" * 40,
        f"Generated: {today.strftime('%B %d, %Y')}",
        "",
        "CLIENT OVERVIEW",
        "=" * 40,
        f"Total clients:      {stats['total']}",
        f"Average APAT score: {stats['avg_score']}/21",
        f"Standard APAT:      {stats['apat_count']}",
        f"PL-APAT:            {stats['pl_apat_count']}",
        "",
        "PRIORITY BREAKDOWN",
        "=" * 40,
    ]
    for level, count in stats["priority_counts"].items():
        if count:
            lines.append(f"  {level}: {count}")

    lines += [
        "",
        "FOLLOW-UP STATUS",
        "=" * 40,
        f"  Overdue:   {stats['overdue']}",
        f"  Upcoming:  {stats['upcoming']}",
        f"  Completed: {stats['complete']}",
        "",
        "MOST COMMON BARRIERS",
        "=" * 40,
    ]
    for label, count in stats["sorted_barriers"]:
        if count:
            lines.append(f"  {label}: {count}")

    if stats["sorted_trajectories"]:
        lines += ["", "CLIENT TRAJECTORIES", "=" * 40]
        for traj, count in stats["sorted_trajectories"]:
            lines.append(f"  {traj}: {count}")

    return export_to_text(filename, "\n".join(lines))