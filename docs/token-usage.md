"""
Token Usage Tracking Guide

Detailed documentation on how token usage is tracked,
stored, and reported.
"""

# Token Usage Tracking

## Overview

Every LLM API call made by the screener is tracked with:
- Prompt tokens (input)
- Completion tokens (output)
- Estimated cost (USD)
- Latency (ms)
- Operation type
- Model used
- Related token address
- Session ID

## Operations Tracked

| Operation | Description | Avg Tokens | Avg Cost |
|-----------|-------------|-----------|----------|
| `screen_risk` | Risk scoring analysis | 1,081 | $0.0011 |
| `screen_narrative` | Narrative analysis | 701 | $0.0007 |
| `screen_contract` | Contract safety analysis | 1,770 | $0.0018 |
| `screen_summary` | Final summary generation | 500 | $0.0005 |
| `rugcheck` | Deep security analysis | 2,000 | $0.0020 |
| `alert_check` | Alert condition evaluation | 800 | $0.0008 |

## Database Schema

```sql
-- Per-call tracking
CREATE TABLE token_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    operation TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt_tokens INTEGER NOT NULL,
    completion_tokens INTEGER NOT NULL,
    total_tokens INTEGER NOT NULL,
    estimated_cost_usd REAL NOT NULL,
    latency_ms INTEGER,
    token_address TEXT,
    session_id TEXT,
    metadata TEXT
);

-- Session aggregation
CREATE TABLE usage_sessions (
    session_id TEXT PRIMARY KEY,
    started_at DATETIME,
    ended_at DATETIME,
    total_prompt_tokens INTEGER DEFAULT 0,
    total_completion_tokens INTEGER DEFAULT 0,
    total_cost_usd REAL DEFAULT 0,
    analysis_count INTEGER DEFAULT 0
);
```

## Cost Calculation

Cost is calculated per-model using published pricing:

```python
# Example: gpt-4o-mini
# Input: $0.15 / 1M tokens
# Output: $0.60 / 1M tokens

prompt_cost = (prompt_tokens / 1_000_000) * 0.15
completion_cost = (completion_tokens / 1_000_000) * 0.60
total_cost = prompt_cost + completion_cost
```

## Supported Models

| Model | Input $/1M | Output $/1M |
|-------|-----------|------------|
| gpt-4o-mini | $0.15 | $0.60 |
| gpt-4o | $2.50 | $10.00 |
| deepseek-chat | $0.14 | $0.28 |
| mimo-v2.5 | $0.10 | $0.40 |
| mimo-v2.5-pro | $0.20 | $0.80 |

## Usage Reports

### Via Telegram
```
/usage          — Today's report
/usage 7        — Last 7 days
/usage 30       — Last 30 days
```

### Via Python
```python
from src.llm.token_tracker import TokenTracker

tracker = TokenTracker(db)

# Daily summary
summary = tracker.get_daily_summary()
print(f"Today: {summary['total_tokens']:,} tokens, ${summary['total_cost_usd']:.4f}")

# Cumulative
cumulative = tracker.get_cumulative()
print(f"All time: {cumulative['total_tokens']:,} tokens, ${cumulative['total_cost_usd']:.4f}")

# Formatted report
report = tracker.format_usage_report(days=7)
print(report)
```

## Cost Optimization Tips

1. **Use cheaper models** — `gpt-4o-mini` or `mimo-v2.5` for routine checks
2. **Cache results** — Don't re-analyze tokens within 1 hour
3. **Batch alerts** — Check multiple alerts in one LLM call
4. **Reduce prompt size** — Only send relevant token data fields
5. **Set max_tokens** — Limit response length for simple operations
