"""
SQLite Database Manager

Handles all database operations for token usage tracking,
alert history, and scan history.
"""

import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional


class Database:
    """SQLite database manager for the screener."""

    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self):
        """Initialize database tables."""
        conn = self._get_conn()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS token_usage (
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

                CREATE TABLE IF NOT EXISTS usage_sessions (
                    session_id TEXT PRIMARY KEY,
                    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    ended_at DATETIME,
                    total_prompt_tokens INTEGER DEFAULT 0,
                    total_completion_tokens INTEGER DEFAULT 0,
                    total_cost_usd REAL DEFAULT 0,
                    analysis_count INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS screen_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    token_address TEXT NOT NULL,
                    token_name TEXT,
                    token_symbol TEXT,
                    chain TEXT DEFAULT 'base',
                    score INTEGER,
                    risk_level TEXT,
                    llm_summary TEXT,
                    prompt_tokens INTEGER,
                    completion_tokens INTEGER,
                    cost_usd REAL
                );

                CREATE TABLE IF NOT EXISTS buy_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    token_address TEXT NOT NULL,
                    token_symbol TEXT,
                    eth_amount REAL NOT NULL,
                    tx_hash TEXT,
                    status TEXT DEFAULT 'pending',
                    filled_at DATETIME,
                    fill_price REAL,
                    current_value REAL,
                    pnl_percent REAL
                );

                CREATE TABLE IF NOT EXISTS sell_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    token_address TEXT NOT NULL,
                    token_symbol TEXT,
                    token_amount REAL,
                    eth_received REAL,
                    tx_hash TEXT,
                    pnl_percent REAL
                );

                CREATE TABLE IF NOT EXISTS custom_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    token_address TEXT NOT NULL,
                    token_symbol TEXT,
                    alert_type TEXT NOT NULL,
                    threshold REAL,
                    is_active INTEGER DEFAULT 1,
                    triggered_at DATETIME
                );

                CREATE TABLE IF NOT EXISTS snipe_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    token_address TEXT NOT NULL,
                    token_symbol TEXT,
                    eth_amount REAL NOT NULL,
                    max_price REAL,
                    status TEXT DEFAULT 'waiting',
                    tx_hash TEXT,
                    filled_at DATETIME
                );

                CREATE INDEX IF NOT EXISTS idx_usage_timestamp ON token_usage(timestamp);
                CREATE INDEX IF NOT EXISTS idx_usage_operation ON token_usage(operation);
                CREATE INDEX IF NOT EXISTS idx_usage_session ON token_usage(session_id);
                CREATE INDEX IF NOT EXISTS idx_screen_token ON screen_history(token_address);
                CREATE INDEX IF NOT EXISTS idx_buys_token ON buy_orders(token_address);
            """)
            conn.commit()
        finally:
            conn.close()

    # ─── Token Usage Tracking ───

    def log_usage(self, operation: str, model: str, prompt_tokens: int,
                  completion_tokens: int, cost_usd: float,
                  latency_ms: int = None, token_address: str = None,
                  session_id: str = None, metadata: dict = None):
        """Log a single LLM API call."""
        conn = self._get_conn()
        try:
            conn.execute("""
                INSERT INTO token_usage
                (operation, model, prompt_tokens, completion_tokens, total_tokens,
                 estimated_cost_usd, latency_ms, token_address, session_id, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                operation, model, prompt_tokens, completion_tokens,
                prompt_tokens + completion_tokens, cost_usd, latency_ms,
                token_address, session_id,
                json.dumps(metadata) if metadata else None,
            ))
            conn.commit()
        finally:
            conn.close()

    def get_usage_summary(self, days: int = 1) -> dict:
        """Get usage summary for the last N days."""
        conn = self._get_conn()
        try:
            row = conn.execute("""
                SELECT
                    COUNT(*) as total_calls,
                    SUM(prompt_tokens) as total_prompt,
                    SUM(completion_tokens) as total_completion,
                    SUM(total_tokens) as total_tokens,
                    SUM(estimated_cost_usd) as total_cost,
                    AVG(latency_ms) as avg_latency
                FROM token_usage
                WHERE timestamp >= datetime('now', ?)
            """, (f"-{days} days",)).fetchone()

            breakdown = conn.execute("""
                SELECT
                    operation,
                    COUNT(*) as calls,
                    SUM(total_tokens) as tokens,
                    SUM(estimated_cost_usd) as cost
                FROM token_usage
                WHERE timestamp >= datetime('now', ?)
                GROUP BY operation
                ORDER BY tokens DESC
            """, (f"-{days} days",)).fetchall()

            return {
                "period_days": days,
                "total_calls": row["total_calls"] or 0,
                "total_prompt_tokens": row["total_prompt"] or 0,
                "total_completion_tokens": row["total_completion"] or 0,
                "total_tokens": row["total_tokens"] or 0,
                "total_cost_usd": round(row["total_cost"] or 0, 4),
                "avg_latency_ms": round(row["avg_latency"] or 0, 1),
                "avg_tokens_per_call": round((row["total_tokens"] or 0) / max(row["total_calls"] or 1, 1)),
                "avg_cost_per_call": round((row["total_cost"] or 0) / max(row["total_calls"] or 1, 1), 6),
                "breakdown": [
                    {
                        "operation": r["operation"],
                        "calls": r["calls"],
                        "tokens": r["tokens"],
                        "cost_usd": round(r["cost"], 4),
                        "pct": round(r["tokens"] / max(row["total_tokens"] or 1, 1) * 100, 1),
                    }
                    for r in breakdown
                ],
            }
        finally:
            conn.close()

    def get_cumulative_usage(self) -> dict:
        """Get all-time cumulative usage."""
        conn = self._get_conn()
        try:
            row = conn.execute("""
                SELECT
                    COUNT(*) as total_calls,
                    SUM(prompt_tokens) as total_prompt,
                    SUM(completion_tokens) as total_completion,
                    SUM(total_tokens) as total_tokens,
                    SUM(estimated_cost_usd) as total_cost,
                    MIN(timestamp) as first_call,
                    MAX(timestamp) as last_call
                FROM token_usage
            """).fetchone()

            return {
                "total_calls": row["total_calls"] or 0,
                "total_prompt_tokens": row["total_prompt"] or 0,
                "total_completion_tokens": row["total_completion"] or 0,
                "total_tokens": row["total_tokens"] or 0,
                "total_cost_usd": round(row["total_cost"] or 0, 4),
                "first_call": row["first_call"],
                "last_call": row["last_call"],
            }
        finally:
            conn.close()

    # ─── Screen History ───

    def log_screen(self, token_address: str, token_name: str, token_symbol: str,
                   score: int, risk_level: str, llm_summary: str,
                   prompt_tokens: int, completion_tokens: int, cost_usd: float):
        """Log a token screening result."""
        conn = self._get_conn()
        try:
            conn.execute("""
                INSERT INTO screen_history
                (token_address, token_name, token_symbol, score, risk_level,
                 llm_summary, prompt_tokens, completion_tokens, cost_usd)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                token_address, token_name, token_symbol, score, risk_level,
                llm_summary, prompt_tokens, completion_tokens, cost_usd,
            ))
            conn.commit()
        finally:
            conn.close()

    # ─── Buy Orders ───

    def log_buy(self, token_address: str, token_symbol: str, eth_amount: float,
                tx_hash: str = None) -> int:
        """Log a buy order."""
        conn = self._get_conn()
        try:
            cursor = conn.execute("""
                INSERT INTO buy_orders (token_address, token_symbol, eth_amount, tx_hash)
                VALUES (?, ?, ?, ?)
            """, (token_address, token_symbol, eth_amount, tx_hash))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_portfolio(self) -> list[dict]:
        """Get current portfolio positions."""
        conn = self._get_conn()
        try:
            rows = conn.execute("""
                SELECT
                    token_address,
                    token_symbol,
                    SUM(eth_amount) as total_eth_in,
                    COUNT(*) as buy_count,
                    MIN(timestamp) as first_buy
                FROM buy_orders
                WHERE status != 'cancelled'
                GROUP BY token_address
                ORDER BY total_eth_in DESC
            """).fetchall()

            return [dict(r) for r in rows]
        finally:
            conn.close()

    # ─── Alerts ───

    def add_alert(self, token_address: str, token_symbol: str,
                  alert_type: str, threshold: float) -> int:
        """Add a custom price alert."""
        conn = self._get_conn()
        try:
            cursor = conn.execute("""
                INSERT INTO custom_alerts (token_address, token_symbol, alert_type, threshold)
                VALUES (?, ?, ?, ?)
            """, (token_address, token_symbol, alert_type, threshold))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_active_alerts(self) -> list[dict]:
        """Get all active alerts."""
        conn = self._get_conn()
        try:
            rows = conn.execute("""
                SELECT * FROM custom_alerts WHERE is_active = 1
                ORDER BY created_at DESC
            """).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
