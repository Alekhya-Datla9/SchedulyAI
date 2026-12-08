def focus_session_summary(focus_minutes, break_minutes, rounds):
    if focus_minutes < 1 or break_minutes < 0 or rounds < 1:
        raise ValueError("Focus and round values must be positive; break cannot be negative.")
    return {
        "rounds": rounds,
        "focus_total": focus_minutes * rounds,
        "break_total": break_minutes * max(0, rounds - 1),
        "schedule": [
            {"step":i+1, "type":"Focus", "minutes":focus_minutes} if i == 0
            else {"step":i+1, "type":"Break" if i % 2 else "Focus",
                  "minutes":break_minutes if i % 2 else focus_minutes}
            for i in range(2*rounds-1)
        ]
    }
