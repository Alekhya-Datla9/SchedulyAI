def approval_message(proposal):
    return (
        f"Proposed calendar change: {proposal.get('title', 'Study session')}\\n"
        f"Date: {proposal['date']}\\n"
        f"Time: {proposal['start']}–{proposal['end']}\\n"
        "Nothing will be written to the calendar until you approve."
    )
