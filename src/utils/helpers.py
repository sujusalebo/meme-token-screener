"""
Utility Helpers
"""

import re
from datetime import datetime


def shorten_address(address: str, chars: int = 6) -> str:
    """Shorten an Ethereum address for display."""
    if not address or len(address) < 10:
        return address
    return f"{address[:chars]}...{address[-chars:]}"


def format_number(num: float, decimals: int = 2) -> str:
    """Format a number with appropriate suffix."""
    if num >= 1_000_000:
        return f"{num / 1_000_000:.{decimals}f}M"
    elif num >= 1_000:
        return f"{num / 1_000:.{decimals}f}K"
    else:
        return f"{num:.{decimals}f}"


def format_usd(amount: float) -> str:
    """Format as USD string."""
    if amount >= 1_000_000:
        return f"${amount / 1_000_000:.2f}M"
    elif amount >= 1_000:
        return f"${amount / 1_000:.2f}K"
    else:
        return f"${amount:.4f}"


def is_valid_address(address: str) -> bool:
    """Check if a string is a valid Ethereum address."""
    return bool(re.match(r'^0x[a-fA-F0-9]{40}$', address))


def time_ago(timestamp: datetime) -> str:
    """Convert timestamp to relative time string."""
    now = datetime.utcnow()
    diff = now - timestamp

    seconds = diff.total_seconds()
    if seconds < 60:
        return f"{int(seconds)}s ago"
    elif seconds < 3600:
        return f"{int(seconds / 60)}m ago"
    elif seconds < 86400:
        return f"{int(seconds / 3600)}h ago"
    else:
        return f"{int(seconds / 86400)}d ago"
