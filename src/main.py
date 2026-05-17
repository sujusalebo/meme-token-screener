"""
Meme Token Screener — Main Entry Point

Initializes all components and starts the Telegram bot.
"""

import asyncio
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from src.core.config import load_config
from src.core.database import Database
from src.llm.agent import LLMAgent
from src.llm.token_tracker import TokenTracker
from src.scanner.dexscreener import DexScreenerClient
from src.wallet.base_chain import BaseWallet
from src.telegram_bot.bot import create_bot
from src.utils.logger import setup_logging

logger = logging.getLogger(__name__)


async def main():
    """Initialize and run the meme token screener."""
    # Load environment
    load_dotenv()

    # Setup logging
    setup_logging()

    logger.info("Starting Meme Token Screener...")

    # Initialize components
    config = load_config()
    db = Database(os.getenv("USAGE_DB_PATH", "./data/token_usage.db"))
    token_tracker = TokenTracker(db)
    llm_agent = LLMAgent(config["llm"], token_tracker)
    dex_client = DexScreenerClient(config["dexscreener"])
    wallet = BaseWallet(config["wallet"])

    logger.info("Components initialized:")
    logger.info(f"  LLM Model: {config['llm']['model']}")
    logger.info(f"  LLM API Base: {config['llm']['api_base']}")
    logger.info(f"  Base RPC: {config['wallet']['rpc_url']}")
    logger.info(f"  Wallet: {config['wallet']['address']}")
    logger.info(f"  Usage DB: {config['usage']['db_path']}")

    # Create and start bot
    bot = create_bot(
        config=config,
        llm_agent=llm_agent,
        dex_client=dex_client,
        wallet=wallet,
        token_tracker=token_tracker,
        db=db,
    )

    logger.info("Bot starting...")
    await bot.run_polling()


if __name__ == "__main__":
    asyncio.run(main())
