import json
from pathlib import Path
from datetime import datetime, date, time, timedelta

ROOT = Path(__file__).resolve().parents[1]
CALENDAR_PATH = ROOT / "data" / "calendar.json"

def read_calendar():
    with CALENDAR_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data.get("events"), list):
        raise ValueError("Calendar JSON must contain an events list.")
    return data

def write_calendar(data):
    # Atomic replacement helps avoid partially written calendar files.
    temp = CALENDAR_PATH.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    temp.replace(CALENDAR_PATH)

def parse_dt(day, hhmm):
    return datetime.combine(date.fromisoformat(day), time.fromisoformat(hhmm))

def overlaps(a_start, a_end, b_start, b_end):
    return a_start < b_end and b_start < a_end

def event_conflicts(candidate, events, ignore_id=None):
    start = parse_dt(candidate["date"], candidate["start"])
    end = parse_dt(candidate["date"], candidate["end"])
    if end <= start:
        raise ValueError("Event end must be later than its start.")
    conflicts = []
    for event in events:
        if event["id"] == ignore_id or event["date"] != candidate["date"]:
            continue
        other_start = parse_dt(event["date"], event["start"])
        other_end = parse_dt(event["date"], event["end"])
        if overlaps(start, end, other_start, other_end):
            conflicts.append(event)
    return conflicts

def find_free_slots(day, duration_minutes, events, day_start="08:00", day_end="20:00", step_minutes=15):
    if duration_minutes <= 0:
        raise ValueError("Duration must be greater than zero.")
    start_bound = parse_dt(day, day_start)
    end_bound = parse_dt(day, day_end)
    if end_bound <= start_bound:
        raise ValueError("Daily end time must be later than start time.")
    slots = []
    cursor = start_bound
    duration = timedelta(minutes=duration_minutes)
    while cursor + duration <= end_bound:
        candidate = {
            "date": day,
            "start": cursor.strftime("%H:%M"),
            "end": (cursor + duration).strftime("%H:%M")
        }
        if not event_conflicts(candidate, events):
            slots.append(candidate)
        cursor += timedelta(minutes=step_minutes)
    return slots

def add_event(data, event):
    if any(e["id"] == event["id"] for e in data["events"]):
        raise ValueError("Event ID already exists.")
    if event_conflicts(event, data["events"]):
        raise ValueError("New event conflicts with an existing event.")
    data["events"].append(event)
    write_calendar(data)
