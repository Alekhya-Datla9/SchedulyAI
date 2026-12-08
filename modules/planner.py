from datetime import date, timedelta
from .calendar_tools import read_calendar, find_free_slots

def profile_defaults():
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "data" / "user_preferences.json"
    return json.loads(path.read_text(encoding="utf-8"))

def exam_priority(exam_date, topics):
    """Transparent heuristic: sooner exams and less-prepared topics rank higher."""
    days_left = max(0, (date.fromisoformat(exam_date) - date.today()).days)
    urgency = max(1, 30 - days_left)
    ranked = []
    for topic in topics:
        status = topic.get("status", "Not Started")
        gap = {"Not Started":3, "In Progress":2, "Revised":1}.get(status, 2)
        ranked.append({**topic, "priority_score": urgency * gap})
    return sorted(ranked, key=lambda x: x["priority_score"], reverse=True)

def create_weekly_plan(subjects, mode, daily_start, daily_end, session_minutes, max_hours):
    data = read_calendar()
    plan = []
    today = date.today()
    remaining = max(1, int(max_hours * 60))
    for offset in range(7):
        day = (today + timedelta(days=offset)).isoformat()
        for subject in subjects:
            if remaining < session_minutes:
                break
            slots = find_free_slots(day, session_minutes, data["events"], daily_start, daily_end)
            if slots:
                slot = slots[0]
                plan.append({"subject":subject, **slot, "mode":mode, "approval_required":True})
                # Reserve in-memory so another proposed session doesn't overlap.
                data["events"].append({"id":f"temp-{len(plan)}","title":subject,"type":"study",
                    "date":day,"start":slot["start"],"end":slot["end"],"protected":False})
                remaining -= session_minutes
    return plan

def recover_missed_session(event_id):
    data = read_calendar()
    event = next((e for e in data["events"] if e["id"] == event_id), None)
    if not event or event.get("type") != "study":
        return {"status":"blocked","message":"Choose an existing study session."}
    if event.get("protected"):
        return {"status":"blocked","message":"Protected events cannot be moved."}
    from datetime import datetime
    mins = int((datetime.strptime(event["end"],"%H:%M") - datetime.strptime(event["start"],"%H:%M")).total_seconds()/60)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    slots = find_free_slots(tomorrow, mins, data["events"])
    if not slots:
        return {"status":"no_slot","message":"No recovery slot found for tomorrow."}
    proposal = dict(event)
    proposal.update({"date":tomorrow,"start":slots[0]["start"],"end":slots[0]["end"],"status":"pending"})
    return {"status":"proposal","proposal":proposal}
