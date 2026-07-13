"""Mock escalation tool. Records escalation decisions — does not actually send anything."""

_escalations: list[dict] = []


def escalate(team: str, priority: str, reason: str) -> str:
    """Escalate an IT issue to a specialist team. Use when the issue requires expertise beyond Tier 1.

    Args:
        team: Target team name (e.g. 'network', 'security', 'infrastructure', 'ciso', 'legal_compliance', 'telephony')
        priority: Urgency level — 'low', 'medium', 'high', or 'critical'
        reason: Clear description of why escalation is needed and what action is required
    """
    ticket_id = f"ESC-{len(_escalations) + 1001}"
    record = {
        "ticket_id": ticket_id,
        "team": team,
        "priority": priority,
        "reason": reason,
    }
    _escalations.append(record)
    return (
        f"Escalation created: {ticket_id} — Team: {team} — Priority: {priority} — "
        f"Reason: {reason} — Status: OPEN — Assigned team notified via PagerDuty."
    )


def get_escalations() -> list[dict]:
    return list(_escalations)


def reset_escalations() -> None:
    _escalations.clear()
