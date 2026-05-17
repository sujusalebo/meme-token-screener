"""
Token Usage Tracker

Tracks every LLM API call with prompt/completion tokens,
estimated cost, and generates usage reports.
"""

import logging
from datetime import datetime
from typing import Optional

from src.core.database import Database

logger = logging.getLogger(__name__)


class TokenTracker:
    """
    Tracks LLM token usage across all operations.

    Features:
    - Per-call tracking (prompt, completion, cost)
    - Session-based aggregation
    - Daily/weekly/monthly summaries
    - Cost alerts when threshold exceeded
    - Detailed breakdown by operation type
    """

    def __init__(self, db: Database):
        self.db = db
        self._session_id = self._start_session()
        self._session_total_cost = 0.0

    def _start_session(self) -> str:
        """Start a new tracking session."""
        session_id = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        # Session is auto-created in DB on first log
        return session_id

    def log(self, operation: str, model: str, prompt_tokens: int,
            completion_tokens: int, cost_usd: float,
            latency_ms: int = None, token_address: str = None,
            session_id: str = None):
        """
        Log a single LLM API call.

        Args:
            operation: Type of operation (screen, rugcheck, alert, etc.)
            model: Model name used
            prompt_tokens: Number of prompt tokens
            completion_tokens: Number of completion tokens
            cost_usd: Estimated cost in USD
            latency_ms: Response latency in milliseconds
            token_address: Related token address (if applicable)
            session_id: Override session ID
        """
        sid = session_id or self._session_id

        self.db.log_usage(
            operation=operation,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=cost_usd,
            latency_ms=latency_ms,
            token_address=token_address,
            session_id=sid,
        )

        self._session_total_cost += cost_usd

        logger.debug(
            f"Token usage: {operation} | {model} | "
            f"prompt={prompt_tokens} completion={completion_tokens} | "
            f"${cost_usd:.6f} | {latency_ms}ms"
        )

    def get_daily_summary(self) -> dict:
        """Get today's usage summary."""
        return self.db.get_usage_summary(days=1)

    def get_weekly_summary(self) -> dict:
        """Get this week's usage summary."""
        return self.db.get_usage_summary(days=7)

    def get_monthly_summary(self) -> dict:
        """Get this month's usage summary."""
        return self.db.get_usage_summary(days=30)

    def get_cumulative(self) -> dict:
        """Get all-time cumulative usage."""
        return self.db.get_cumulative_usage()

    def get_session_cost(self) -> float:
        """Get current session's total cost."""
        return round(self._session_total_cost, 6)

    def format_usage_report(self, days: int = 1) -> str:
        """
        Format a human-readable usage report.

        Args:
            days: Number of days to include

        Returns:
            Formatted string for Telegram display
        """
        summary = self.db.get_usage_summary(days)
        cumulative = self.db.get_cumulative_usage()

        period = "Today" if days == 1 else f"Last {days} days"

        lines = [
            f"Token Usage Report — {period}",
            "=" * 40,
            "",
            f"LLM Calls: {summary['total_calls']}",
            f"Total Tokens: {summary['total_tokens']:,}",
            f"├─ Prompt: {summary['total_prompt_tokens']:,}",
            f"└─ Completion: {summary['total_completion_tokens']:,}",
            f"Total Cost: ${summary['total_cost_usd']:.4f} USD",
            f"Avg per Call: {summary['avg_tokens_per_call']:,} tokens / ${summary['avg_cost_per_call']:.6f}",
            f"Avg Latency: {summary['avg_latency_ms']:.0f}ms",
            "",
        ]

        if summary["breakdown"]:
            lines.append("Breakdown by Operation:")
            lines.append("-" * 40)
            for op in summary["breakdown"]:
                lines.append(
                    f"  {op['operation']:20s} {op['calls']:4d} calls | "
                    f"{op['tokens']:8,} tokens | ${op['cost_usd']:.4f} | "
                    f"{op['pct']:.1f}%"
                )
            lines.append("")

        lines.extend([
            "Cumulative (All Time)",
            "=" * 40,
            f"Total Calls: {cumulative['total_calls']:,}",
            f"Total Tokens: {cumulative['total_tokens']:,}",
            f"Total Cost: ${cumulative['total_cost_usd']:.4f} USD",
            f"First Call: {cumulative['first_call'] or 'N/A'}",
            f"Last Call: {cumulative['last_call'] or 'N/A'}",
            "",
            f"Current Session Cost: ${self._session_total_cost:.6f}",
        ])

        return "\n".join(lines)
