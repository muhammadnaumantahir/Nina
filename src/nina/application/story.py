"""Plain-language day-by-day view of recorded evidence for the Nina Core screens."""

from datetime import date, datetime

NAMES = {
    "task.create": "Create task", "task.edit": "Edit task", "task.list": "List tasks",
    "task.reminder": "Find due reminder", "task.snooze": "Snooze reminder",
    "task.complete": "Complete task", "task.reopen": "Reopen task",
    "task.dismiss": "Dismiss reminder", "task.remove": "Remove task",
    "task.prioritize": "Prioritize tasks",
}


def _day(stamp: str) -> date:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().date()


def _checks(verification):
    return [{"name": name, "passed": bool(ok)}
            for name, ok in verification.get("checks", {}).items()]


def _change(row, records):
    """One activation or rollback, described only from what the ledger holds."""
    event = row["event"]
    detail = event["details"]
    run = [r["event"]["details"] for r in records if r["run_id"] == row["run_id"]]
    why = next((d["why"]["explanation"] for d in reversed(run) if d.get("why")), "")
    base = {"eventId": row["event_id"], "tests": [], "kept": ""}
    if event["kind"] == "priority_reverted":
        return {**base, "headline": "Priority rolled back", "title": "Task priority rolled back",
                "before": "The newer priority revision was active.",
                "after": "The earlier approved state is active again.",
                "why": "You asked for a rollback.",
                "how": "Restored a saved checkpoint. History is kept."}
    operation = detail.get("operation", "create")
    version = detail["capability"]["version"]
    text = {
        "create": ("Priority skill added", f"Task priority added (v{version})",
                   "Nina could not prioritize tasks.",
                   "Nina classifies and orders tasks by deadline."),
        "improve": ("Priority improved", f"Task priority v{version - 1} → v{version}",
                    "Priority used the deadline only.",
                    "Priority also uses marked importance."),
        "repair": ("Priority repaired", f"Task priority repaired (v{version})",
                   "A deliberately faulted copy failed its test.",
                   "A regenerated version passes the same tests."),
    }[operation]
    verification = detail.get("verification_on_approval", detail.get("verification", {}))
    checks = _checks(verification)
    passed = sum(c["passed"] for c in checks)
    model = detail.get("model", {})
    maker = f" by {model['provider']} {model['model']}" if model else ""
    kept = f"{passed} of {len(checks)} checks passed."
    if operation != "create" and checks and passed == len(checks):
        kept = "Deadline behaviour still passes its tests. " + kept
    return {**base, "headline": text[0], "title": text[1], "before": text[2], "after": text[3],
            "why": why, "how": f"Generated{maker}, tested, approved by you, activated.",
            "kept": kept, "tests": checks}


def build_days(baseline, records, today=None):
    """Newest day first; Day 0 is the frozen baseline. Empty until a baseline exists."""
    if not baseline:
        return []
    start = _day(baseline["captured_at"])
    changes = {}
    for row in records:
        if row["event"]["kind"] in ("priority_activated", "priority_reverted"):
            number = max(0, (_day(row["event"]["utc"]) - start).days)
            changes.setdefault(number, []).append(_change(row, records))
    last = max([((today or date.today()) - start).days, 0, *changes])
    # A long gap is summarized: keep the days that changed, plus today and Day 0.
    numbers = range(last, -1, -1) if last <= 30 else sorted({*changes, last, 0}, reverse=True)
    total = len(baseline["registry"])
    origin = {
        "eventId": "baseline", "title": "Day 0 · Starting point", "headline": "", "before": "",
        "after": f"{total} task operations, frozen as the baseline.",
        "why": "To compare every later change against real code.",
        "how": "Captured on this computer.", "kept": "", "tests": [],
    }
    days = []
    for number in numbers:
        found = list(reversed(changes.get(number, [])))
        headline = found[0]["headline"] if found else "No change"
        if number == 0:
            headline = headline if found else f"Baseline: {total} task operations"
            found.append(origin)
        current = number == last and number == ((today or date.today()) - start).days
        label = f"Day {number}" + (" · Today" if current else "")
        days.append({"number": number, "label": label, "headline": headline, "changes": found})
    return days


def build_capabilities(baseline, catalogue, days, fallback):
    """Baseline operations plus generated ones, with when each appeared or changed."""
    origin = baseline["registry"] if baseline else fallback
    rows = [{"name": NAMES.get(c["capability_id"], c["intent"]),
             "since": "Since Day 0" if baseline else "Built in",
             "status": "Unchanged" if baseline else "", "changed": False} for c in origin]
    active = [c for c in catalogue if c["lifecycle"] == "active" and c["origin"] == "generated"]
    events = {change["eventId"]: (day["number"], change)
              for day in days for change in day["changes"]}
    added = min((n for n, change in events.values()
                 if change["headline"] == "Priority skill added"), default=None)
    for capability in active:
        number = events.get(capability["event_id"], (None,))[0]
        version = capability["version"]
        verb = "Repaired" if capability.get("operation") == "repair" else "Improved"
        rows.append({
            "name": NAMES.get(capability["capability_id"], capability["intent"]),
            "since": f"Added Day {added}" if added is not None else "Generated",
            "status": f"{verb} Day {number} · v{version}" if version > 1 and number is not None
            else f"New · v{version}",
            "changed": True,
        })
    return {"baseline": len(origin), "generated": len(active),
            "active": len(origin) + len(active), "rows": rows, "recorded": bool(baseline)}
