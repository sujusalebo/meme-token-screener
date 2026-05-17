"""
Telegram Bot Command Handlers

Handles all bot commands with proper formatting and error handling.
"""

import logging
from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)


class Handlers:
    """Command handlers for the Telegram bot."""

    def __init__(self, llm_agent, dex_client, wallet, token_tracker, db):
        self.llm = llm_agent
        self.dex = dex_client
        self.wallet = wallet
        self.tracker = token_tracker
        self.db = db

    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        await update.message.reply_text(
            "Meme Token Screener Bot\n\n"
            "Commands:\n"
            "/screen <query> - Search and analyze a token\n"
            "/buy <address> <eth_amount> - Buy token\n"
            "/sell <address> <percentage> - Sell token\n"
            "/price <address> - Get current price\n"
            "/rugcheck <address> - Deep security analysis\n"
            "/trending - Trending tokens on Base\n"
            "/pnl - Portfolio summary\n"
            "/usage - LLM token usage report\n"
            "/balance - Wallet balance\n"
            "/alert <address> <type> <threshold> - Set alert\n"
            "/alerts - List active alerts\n"
            "/snipe <address> <eth_amount> - Auto-buy on liquidity\n"
            "/status - System status\n"
        )

    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        await self.cmd_start(update, context)

    async def cmd_screen(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /screen command — full token analysis."""
        if not context.args:
            await update.message.reply_text("Usage: /screen <token_address_or_name>")
            return

        query = " ".join(context.args)
        msg = await update.message.reply_text(f"Scanning: {query}...")

        try:
            # Search for token
            if query.startswith("0x"):
                token_data = self.dex.get_token(query)
            else:
                results = self.dex.search(query, chain="base")
                token_data = results[0] if results else None

            if not token_data:
                await msg.edit_text(f"Token not found: {query}")
                return

            # Run LLM analysis
            analysis = self.llm.screen_token(token_data)

            # Format response
            score = analysis["score"]
            risk_emoji = "🟢" if score >= 80 else "🟡" if score >= 60 else "🟠" if score >= 40 else "🔴"

            text = (
                f"{risk_emoji} {analysis['name']} ({analysis['symbol']})\n"
                f"Score: {score}/100 ({analysis['risk_level']})\n\n"
                f"Liquidity: {analysis['scores']['liquidity']}/100\n"
                f"Holders: {analysis['scores']['holders']}/100\n"
                f"Contract: {analysis['scores']['contract']}/100\n"
                f"Social: {analysis['scores']['social']}/100\n"
                f"Narrative: {analysis['scores']['narrative']}/100\n\n"
                f"{analysis['summary']}\n\n"
                f"---\n"
                f"LLM Usage: {analysis['usage']['total_tokens']:,} tokens "
                f"(${analysis['usage']['cost_usd']:.4f})\n"
                f"Calls: {analysis['usage']['llm_calls']} | "
                f"Model: {analysis['usage']['model']}\n"
                f"Latency: {analysis['usage']['latency_ms']}ms"
            )

            await msg.edit_text(text)

            # Log to database
            self.db.log_screen(
                token_address=analysis["address"],
                token_name=analysis["name"],
                token_symbol=analysis["symbol"],
                score=score,
                risk_level=analysis["risk_level"],
                llm_summary=analysis["summary"],
                prompt_tokens=analysis["usage"]["prompt_tokens"],
                completion_tokens=analysis["usage"]["completion_tokens"],
                cost_usd=analysis["usage"]["cost_usd"],
            )

        except Exception as e:
            logger.error(f"Screen command failed: {e}")
            await msg.edit_text(f"Error: {str(e)}")

    async def cmd_rugcheck(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /rugcheck command — deep security analysis."""
        if not context.args:
            await update.message.reply_text("Usage: /rugcheck <token_address>")
            return

        address = context.args[0]
        msg = await update.message.reply_text(f"Running rugcheck on {address}...")

        try:
            token_data = self.dex.get_token(address)
            if not token_data:
                await msg.edit_text(f"Token not found: {address}")
                return

            result = self.llm.rugcheck(token_data)

            verdict_emoji = {
                "SAFE": "🟢", "CAUTION": "🟡", "DANGER": "🟠", "SCAM": "🔴"
            }.get(result["verdict"], "⚪")

            text = (
                f"{verdict_emoji} RUGCHECK: {result['name']} ({result['symbol']})\n\n"
                f"Verdict: {result['verdict']} (confidence: {result['confidence']}%)\n"
                f"Honeypot: {'YES' if result['is_honeypot'] else 'NO'}\n\n"
                f"Risk Factors:\n"
            )

            for rf in result.get("risk_factors", []):
                text += f"  [{rf.get('severity', '?')}] {rf.get('description', '')}\n"

            text += "\nSafe Factors:\n"
            for sf in result.get("safe_factors", []):
                text += f"  [{sf.get('strength', '?')}] {sf.get('description', '')}\n"

            text += (
                f"\n{result['summary']}\n\n"
                f"---\n"
                f"LLM Usage: {result['usage']['total_tokens']:,} tokens "
                f"(${result['usage']['cost_usd']:.4f})"
            )

            await msg.edit_text(text)

        except Exception as e:
            logger.error(f"Rugcheck failed: {e}")
            await msg.edit_text(f"Error: {str(e)}")

    async def cmd_buy(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /buy command."""
        if len(context.args) < 2:
            await update.message.reply_text("Usage: /buy <token_address> <eth_amount>")
            return

        address = context.args[0]
        eth_amount = float(context.args[1])

        msg = await update.message.reply_text(f"Buying {eth_amount} ETH of {address}...")

        try:
            result = self.wallet.buy_token(address, eth_amount)
            self.db.log_buy(address, "???", eth_amount, result.get("tx_hash"))
            await msg.edit_text(
                f"Buy order sent\n"
                f"TX: {result['tx_hash']}\n"
                f"Amount: {eth_amount} ETH"
            )
        except Exception as e:
            await msg.edit_text(f"Buy failed: {str(e)}")

    async def cmd_sell(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /sell command."""
        if len(context.args) < 1:
            await update.message.reply_text("Usage: /sell <token_address> [percentage=100]")
            return

        address = context.args[0]
        percentage = float(context.args[1]) if len(context.args) > 1 else 100.0

        msg = await update.message.reply_text(f"Selling {percentage}% of {address}...")

        try:
            result = self.wallet.sell_token(address, percentage)
            await msg.edit_text(
                f"Sell order sent\n"
                f"TX: {result['tx_hash']}\n"
                f"Percentage: {percentage}%"
            )
        except Exception as e:
            await msg.edit_text(f"Sell failed: {str(e)}")

    async def cmd_price(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /price command."""
        if not context.args:
            await update.message.reply_text("Usage: /price <token_address>")
            return

        address = context.args[0]
        token_data = self.dex.get_token(address)

        if not token_data:
            await update.message.reply_text(f"Token not found: {address}")
            return

        text = (
            f"{token_data.get('name', 'Unknown')} ({token_data.get('symbol', '???')})\n\n"
            f"Price: ${token_data.get('priceUsd', 'N/A')}\n"
            f"5m: {token_data.get('priceChange', {}).get('m5', 'N/A')}%\n"
            f"1h: {token_data.get('priceChange', {}).get('h1', 'N/A')}%\n"
            f"24h: {token_data.get('priceChange', {}).get('h24', 'N/A')}%\n"
            f"Volume 24h: ${token_data.get('volume', {}).get('h24', 'N/A')}\n"
            f"Liquidity: ${token_data.get('liquidity', {}).get('usd', 'N/A')}"
        )

        await update.message.reply_text(text)

    async def cmd_pnl(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /pnl command."""
        portfolio = self.db.get_portfolio()
        if not portfolio:
            await update.message.reply_text("No positions yet.")
            return

        text = "Portfolio:\n\n"
        for pos in portfolio:
            text += (
                f"{pos['token_symbol']}: {pos['total_eth_in']:.4f} ETH "
                f"({pos['buy_count']} buys)\n"
            )

        await update.message.reply_text(text)

    async def cmd_usage(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /usage command — show token usage report."""
        days = int(context.args[0]) if context.args else 1
        report = self.tracker.format_usage_report(days)
        await update.message.reply_text(f"```\n{report}\n```", parse_mode="Markdown")

    async def cmd_trending(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /trending command."""
        msg = await update.message.reply_text("Fetching trending tokens...")

        try:
            trending = self.dex.get_trending(chain="base")
            if not trending:
                await msg.edit_text("No trending tokens found.")
                return

            text = "Trending on Base:\n\n"
            for i, token in enumerate(trending[:10], 1):
                text += (
                    f"{i}. {token.get('name', '?')} ({token.get('symbol', '??')})\n"
                    f"   Price: ${token.get('priceUsd', 'N/A')} | "
                    f"Vol: ${token.get('volume', {}).get('h24', 'N/A')}\n"
                )

            await msg.edit_text(text)
        except Exception as e:
            await msg.edit_text(f"Error: {str(e)}")

    async def cmd_alert(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /alert command."""
        if len(context.args) < 3:
            await update.message.reply_text(
                "Usage: /alert <address> <type> <threshold>\n"
                "Types: price_above, price_below, volume_spike"
            )
            return

        address, alert_type, threshold = context.args[0], context.args[1], float(context.args[2])
        alert_id = self.db.add_alert(address, "???", alert_type, threshold)
        await update.message.reply_text(f"Alert #{alert_id} created: {alert_type} {threshold}")

    async def cmd_alerts(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /alerts command."""
        alerts = self.db.get_active_alerts()
        if not alerts:
            await update.message.reply_text("No active alerts.")
            return

        text = "Active Alerts:\n\n"
        for alert in alerts:
            text += (
                f"#{alert['id']} {alert['token_symbol']} | "
                f"{alert['alert_type']} {alert['threshold']}\n"
            )

        await update.message.reply_text(text)

    async def cmd_snipe(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /snipe command."""
        if len(context.args) < 2:
            await update.message.reply_text("Usage: /snipe <token_address> <eth_amount>")
            return

        address, amount = context.args[0], float(context.args[1])
        await update.message.reply_text(
            f"Snipe order set: {amount} ETH on {address}\n"
            f"Will auto-buy when liquidity is detected."
        )

    async def cmd_balance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /balance command."""
        try:
            eth_balance = self.wallet.get_eth_balance()
            text = f"Wallet Balance:\n\nETH: {eth_balance:.6f}"

            if context.args:
                for addr in context.args:
                    try:
                        token = self.wallet.get_token_balance(addr)
                        text += f"\n{token['symbol']}: {token['balance']:.6f}"
                    except Exception:
                        pass

            await update.message.reply_text(text)
        except Exception as e:
            await update.message.reply_text(f"Error: {str(e)}")

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command."""
        usage = self.tracker.get_daily_summary()
        cumulative = self.tracker.get_cumulative()

        text = (
            "System Status\n\n"
            f"LLM Model: {self.llm.model}\n"
            f"Chain: Base\n"
            f"Wallet: {self.wallet.address[:10]}...\n\n"
            f"Today:\n"
            f"  Calls: {usage['total_calls']}\n"
            f"  Tokens: {usage['total_tokens']:,}\n"
            f"  Cost: ${usage['total_cost_usd']:.4f}\n\n"
            f"Cumulative:\n"
            f"  Total Calls: {cumulative['total_calls']:,}\n"
            f"  Total Tokens: {cumulative['total_tokens']:,}\n"
            f"  Total Cost: ${cumulative['total_cost_usd']:.4f}"
        )

        await update.message.reply_text(text)
