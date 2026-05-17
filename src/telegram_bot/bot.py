"""
Telegram Bot

Bot initialization and management.
"""

import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

from src.telegram_bot.handlers import Handlers

logger = logging.getLogger(__name__)


def create_bot(config: dict, llm_agent, dex_client, wallet,
               token_tracker, db) -> "BotWrapper":
    """Create and configure the Telegram bot."""
    return BotWrapper(config, llm_agent, dex_client, wallet, token_tracker, db)


class BotWrapper:
    """Wraps the Telegram bot for easy management."""

    def __init__(self, config, llm_agent, dex_client, wallet,
                 token_tracker, db):
        self.token = config["telegram"]["bot_token"]
        self.handlers = Handlers(
            llm_agent=llm_agent,
            dex_client=dex_client,
            wallet=wallet,
            token_tracker=token_tracker,
            db=db,
        )

    async def run_polling(self):
        """Start the bot with long polling."""
        app = Application.builder().token(self.token).build()

        # Register command handlers
        app.add_handler(CommandHandler("start", self.handlers.cmd_start))
        app.add_handler(CommandHandler("help", self.handlers.cmd_help))
        app.add_handler(CommandHandler("screen", self.handlers.cmd_screen))
        app.add_handler(CommandHandler("buy", self.handlers.cmd_buy))
        app.add_handler(CommandHandler("sell", self.handlers.cmd_sell))
        app.add_handler(CommandHandler("price", self.handlers.cmd_price))
        app.add_handler(CommandHandler("pnl", self.handlers.cmd_pnl))
        app.add_handler(CommandHandler("usage", self.handlers.cmd_usage))
        app.add_handler(CommandHandler("rugcheck", self.handlers.cmd_rugcheck))
        app.add_handler(CommandHandler("trending", self.handlers.cmd_trending))
        app.add_handler(CommandHandler("alert", self.handlers.cmd_alert))
        app.add_handler(CommandHandler("alerts", self.handlers.cmd_alerts))
        app.add_handler(CommandHandler("snipe", self.handlers.cmd_snipe))
        app.add_handler(CommandHandler("balance", self.handlers.cmd_balance))
        app.add_handler(CommandHandler("status", self.handlers.cmd_status))

        logger.info("Bot starting polling...")
        await app.run_polling(drop_pending_updates=True)
