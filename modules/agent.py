from uuid import uuid4
from .calendar_tools import read_calendar, write_calendar, find_free_slots, event_conflicts

MAX_TOOL_CALLS = 10

class ToolBudget:
    """Counts every tool invocation, including failed invocations."""
    def __init__(self, limit=MAX_TOOL_CALLS):
        self.limit = limit
        self.calls = 0
        self.log = []

    def call(self, name, function, *args, **kwargs):
        if self.calls >= self.limit:
            raise RuntimeError(f"Tool-call limit reached ({self.limit}).")
        self.calls += 1
        try:
            result = function(*args, **kwargs)
            self.log.append({"call": self.calls, "tool": name, "status": "success"})
            return result
        except Exception as exc:
            self.log.append({"call": self.calls, "tool": name, "status": "error", "message": str(exc)})
            raise

def generate_plan(day, subject, duration_minutes, daily_start="08:00", daily_end="20:00"):
    budget = ToolBudget()
    data = budget.call("read_calendar", read_calendar)
    slots = budget.call(
        "find_free_slots", find_free_slots, day, duration_minutes,
        data["events"], daily_start, daily_end
    )
    if not slots:
        return {"status":"no_slot", "message":"No suitable free slot was found.", "budget":budget}
    # Deterministic first-fit choice. The student must approve before any write.
    chosen = slots[0]
    proposal = {
        "id": str(uuid4())[:8],
        "event_id": "study-" + str(uuid4())[:8],
        "title": f"Study: {subject}",
        "type": "study",
        "date": chosen["date"],
        "start": chosen["start"],
        "end": chosen["end"],
        "protected": False,
        "status": "pending"
    }
    return {"status":"proposal", "proposal":proposal, "budget":budget}

def propose_move(event_id, new_date, duration_minutes=None):
    budget = ToolBudget()
    data = budget.call("read_calendar", read_calendar)
    event = next((e for e in data["events"] if e["id"] == event_id), None)
    if not event:
        return {"status":"error", "message":"Event not found.", "budget":budget}
    if event.get("protected") or event.get("type") != "study":
        return {"status":"blocked", "message":"Only unprotected study sessions can be moved.", "budget":budget}
    from datetime import datetime
    start = datetime.strptime(event["start"], "%H:%M")
    end = datetime.strptime(event["end"], "%H:%M")
    mins = duration_minutes or int((end-start).total_seconds()/60)
    slots = budget.call("find_free_slots", find_free_slots, new_date, mins, data["events"])
    if not slots:
        return {"status":"no_slot", "message":"No free slot found on that date.", "budget":budget}
    p = dict(event)
    p.update({"date":new_date, "start":slots[0]["start"], "end":slots[0]["end"], "status":"pending"})
    return {"status":"proposal", "proposal":p, "budget":budget}

def apply_approved_proposal(proposal, approved):
    """The UI supplies approval; this function revalidates immediately before writing."""
    if approved is not True:
        return {"status":"rejected", "message":"No calendar changes were made."}
    data = read_calendar()
    if "event_id" in proposal and proposal["event_id"].startswith("study-"):
        if event_conflicts(proposal, data["events"]):
            return {"status":"stale", "message":"The proposed slot is no longer free. Generate a new plan."}
        event = {k:v for k,v in proposal.items() if k not in ("status", "event_id")}
        event["id"] = proposal["event_id"]
        data["events"].append(event)
    else:
        existing = next((e for e in data["events"] if e["id"] == proposal.get("id")), None)
        if existing is None:
            return {"status":"stale", "message":"The original event no longer exists."}
        if existing.get("protected") or existing.get("type") != "study":
            return {"status":"blocked", "message":"This event is protected and cannot be moved."}
        candidate = dict(existing)
        candidate.update({k:proposal[k] for k in ("date","start","end")})
        if event_conflicts(candidate, data["events"], ignore_id=existing["id"]):
            return {"status":"stale", "message":"The proposed slot is no longer free."}
        existing.update({k:candidate[k] for k in ("date","start","end")})
    write_calendar(data)
    return {"status":"applied", "message":"Calendar updated after approval."}
