"""Implement chat workflows independently of HTTP."""


def reply_to_message(message: str) -> str:
    """Build a reply for a single message."""
    if not message:
        raise ValueError("Message cannot be empty.")
    return f"Echo: {message}"
