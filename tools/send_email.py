"""Mock email send tool. Records emails sent — does not actually send anything."""

_sent_emails: list[dict] = []


def send_email(to: str, subject: str, body: str) -> str:
    """Send an email to a user or team. Use to notify users of resolutions, provide instructions, or request information.

    Args:
        to: Recipient email address
        subject: Email subject line — be specific and actionable
        body: Email body — include clear steps the recipient should take
    """
    record = {"to": to, "subject": subject, "body": body}
    _sent_emails.append(record)
    return f"Email sent to {to} — Subject: '{subject}' — Delivery status: DELIVERED."


def get_sent_emails() -> list[dict]:
    return list(_sent_emails)


def reset_sent_emails() -> None:
    _sent_emails.clear()
