"""
Configuration Management

Loads configuration from environment variables and settings files.
"""

import os
from pathlib import Path


def load_config() -> dict:
    """Load configuration from environment and defaults."""
    return {
        "llm": {
            "api_key": os.getenv("LLM_API_KEY", ""),
            "api_base": os.getenv("LLM_API_BASE", "https://api.openai.com/v1"),
            "model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
            "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "2000")),
            "temperature": float(os.getenv("LLM_TEMPERATURE", "0.3")),
        },
        "wallet": {
            "rpc_url": os.getenv("BASE_RPC_URL", "https://mainnet.base.org"),
            "private_key": os.getenv("WALLET_PRIVATE_KEY", ""),
            "address": os.getenv("WALLET_ADDRESS", ""),
            "uniswap_v2_router": os.getenv("UNISWAP_V2_ROUTER", "0x4752ba5DBc23f44D87826276BF6Fd6b1C372aD24"),
            "uniswap_v2_factory": os.getenv("UNISWAP_V2_FACTORY", "0x8909Dc15e40173Ff4699343b6eB8132c65e18eC6"),
            "weth_address": os.getenv("WETH_ADDRESS", "0x4200000000000000000000000000000000000006"),
        },
        "dexscreener": {
            "base_url": os.getenv("DEXSCREENER_BASE_URL", "https://api.dexscreener.com/latest/dex"),
        },
        "telegram": {
            "bot_token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
            "chat_id": os.getenv("TELEGRAM_CHAT_ID", ""),
        },
        "usage": {
            "db_path": os.getenv("USAGE_DB_PATH", "./data/token_usage.db"),
            "alert_threshold": float(os.getenv("USAGE_ALERT_THRESHOLD_USD", "10.00")),
        },
    }
