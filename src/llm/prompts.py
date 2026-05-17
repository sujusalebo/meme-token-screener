"""
LLM Prompt Templates

Structured prompts for each type of analysis.
Designed for consistent JSON output from the LLM.
"""


class Prompts:
    """Prompt templates for LLM agent operations."""

    # ─── Risk Scoring ───

    RISK_SCORING_SYSTEM = """You are a DeFi risk analyst specializing in meme tokens on Base chain.
Analyze the provided token data and return a JSON object with risk scores.

Return ONLY valid JSON with this structure:
{
    "liquidity_score": <0-100>,
    "holder_score": <0-100>,
    "risk_factors": ["<factor1>", "<factor2>"],
    "safe_factors": ["<factor1>", "<factor2>"],
    "liquidity_assessment": "<brief text>",
    "holder_assessment": "<brief text>"
}

Scoring guidelines:
- Liquidity: 100 = deep liquidity ($500k+), 0 = no liquidity
- Holders: 100 = well distributed (1000+ holders), 0 = single holder
- Consider: pool age, volume/liquidity ratio, buy/sell ratio
"""

    def risk_scoring_user(self, token_data: dict) -> str:
        return f"""Analyze this token's risk profile:

Token: {token_data.get('name', 'Unknown')} ({token_data.get('symbol', '???')})
Address: {token_data.get('address', 'N/A')}
Chain: Base

Market Data:
- Price USD: {token_data.get('priceUsd', 'N/A')}
- Price Change 5m: {token_data.get('priceChange', {}).get('m5', 'N/A')}%
- Price Change 1h: {token_data.get('priceChange', {}).get('h1', 'N/A')}%
- Price Change 24h: {token_data.get('priceChange', {}).get('h24', 'N/A')}%
- Volume 24h: ${token_data.get('volume', {}).get('h24', 'N/A')}
- Liquidity USD: ${token_data.get('liquidity', {}).get('usd', 'N/A')}
- FDV: ${token_data.get('fdv', 'N/A')}
- Pair Age: {token_data.get('pairCreatedAt', 'N/A')}

Transactions:
- Buys 5m: {token_data.get('txns', {}).get('m5', {}).get('buys', 'N/A')}
- Sells 5m: {token_data.get('txns', {}).get('m5', {}).get('sells', 'N/A')}
- Buys 1h: {token_data.get('txns', {}).get('h1', {}).get('buys', 'N/A')}
- Sells 1h: {token_data.get('txns', {}).get('h1', {}).get('sells', 'N/A')}

Return JSON only."""

    # ─── Narrative Analysis ───

    NARRATIVE_SYSTEM = """You are a crypto narrative analyst specializing in meme token virality.
Analyze the token's narrative strength and social signals.

Return ONLY valid JSON:
{
    "narrative_score": <0-100>,
    "social_score": <0-100>,
    "narrative_type": "<meme/ai/gaming/political/animal/other>",
    "virality_potential": "<low/medium/high>",
    "narrative_summary": "<1-2 sentences>",
    "social_signals": ["<signal1>", "<signal2>"]
}

Scoring:
- Narrative: 100 = perfect meme timing, strong community, 0 = no narrative
- Social: 100 = trending everywhere, 0 = no social presence
"""

    def narrative_user(self, token_data: dict) -> str:
        return f"""Analyze the narrative strength of:

Token: {token_data.get('name', 'Unknown')} ({token_data.get('symbol', '???')})
Address: {token_data.get('address', 'N/A')}
Chain: Base

Market Activity:
- Volume 24h: ${token_data.get('volume', {}).get('h24', 'N/A')}
- Price Change 1h: {token_data.get('priceChange', {}).get('h1', 'N/A')}%
- Price Change 24h: {token_data.get('priceChange', {}).get('h24', 'N/A')}%
- Buy/Sell Ratio 1h: {token_data.get('txns', {}).get('h1', {}).get('buys', 0)}/{token_data.get('txns', {}).get('h1', {}).get('sells', 0)}

URLs:
- DexScreener: {token_data.get('url', 'N/A')}
- Website: {token_data.get('info', {}).get('websites', ['N/A'])[0] if token_data.get('info', {}).get('websites') else 'N/A'}
- Socials: {token_data.get('info', {}).get('socials', [])}

Return JSON only."""

    # ─── Contract Safety ───

    CONTRACT_SYSTEM = """You are a smart contract security analyst.
Based on the token data provided, assess contract safety.

Return ONLY valid JSON:
{
    "safety_score": <0-100>,
    "is_honeypot": <true/false>,
    "has_mint_function": <true/false>,
    "ownership_renounced": <true/false>,
    "risk_flags": ["<flag1>", "<flag2>"],
    "safety_summary": "<1-2 sentences>"
}

Key indicators:
- Low safety if: very new (< 1 hour), low liquidity, suspiciously high buy ratio
- High safety if: older pair, decent liquidity, balanced buy/sell
"""

    def contract_user(self, token_data: dict) -> str:
        return f"""Assess contract safety for:

Token: {token_data.get('name', 'Unknown')} ({token_data.get('symbol', '???')})
Address: {token_data.get('address', 'N/A')}
Chain: Base

Indicators:
- Pair Age: {token_data.get('pairCreatedAt', 'N/A')}
- Liquidity: ${token_data.get('liquidity', {}).get('usd', 'N/A')}
- FDV: ${token_data.get('fdv', 'N/A')}
- Volume 24h: ${token_data.get('volume', {}).get('h24', 'N/A')}
- Price Change 5m: {token_data.get('priceChange', {}).get('m5', 'N/A')}%
- Buy/Sell 5m: {token_data.get('txns', {}).get('m5', {}).get('buys', 0)}/{token_data.get('txns', {}).get('m5', {}).get('sells', 0)}
- Buy/Sell 1h: {token_data.get('txns', {}).get('h1', {}).get('buys', 0)}/{token_data.get('txns', {}).get('h1', {}).get('sells', 0)}

Return JSON only."""

    # ─── Rugcheck ───

    RUGCHECK_SYSTEM = """You are a blockchain security expert specializing in rug pull detection.
Perform a deep analysis of the token for potential scam indicators.

Return ONLY valid JSON:
{
    "is_honeypot": <true/false>,
    "rug_probability": <0-100>,
    "risk_factors": [
        {"severity": "high/medium/low", "description": "<text>"},
        ...
    ],
    "safe_factors": [
        {"strength": "strong/moderate/weak", "description": "<text>"},
        ...
    ],
    "verdict": "SAFE/CAUTION/DANGER/SCAM",
    "confidence": <0-100>,
    "summary": "<2-3 sentence analysis>"
}
"""

    def rugcheck_user(self, token_data: dict) -> str:
        return f"""Deep security analysis for:

Token: {token_data.get('name', 'Unknown')} ({token_data.get('symbol', '???')})
Address: {token_data.get('address', 'N/A')}
Chain: Base

Full Data:
- Price: ${token_data.get('priceUsd', 'N/A')}
- Liquidity: ${token_data.get('liquidity', {}).get('usd', 'N/A')}
- FDV: ${token_data.get('fdv', 'N/A')}
- Volume 24h: ${token_data.get('volume', {}).get('h24', 'N/A')}
- Pair Created: {token_data.get('pairCreatedAt', 'N/A')}
- 5m: buys={token_data.get('txns', {}).get('m5', {}).get('buys', 0)} sells={token_data.get('txns', {}).get('m5', {}).get('sells', 0)}
- 1h: buys={token_data.get('txns', {}).get('h1', {}).get('buys', 0)} sells={token_data.get('txns', {}).get('h1', {}).get('sells', 0)}
- 6h: buys={token_data.get('txns', {}).get('h6', {}).get('buys', 0)} sells={token_data.get('txns', {}).get('h6', {}).get('sells', 0)}
- 24h: buys={token_data.get('txns', {}).get('h24', {}).get('buys', 0)} sells={token_data.get('txns', {}).get('h24', {}).get('sells', 0)}
- Price Change 5m: {token_data.get('priceChange', {}).get('m5', 'N/A')}%
- Price Change 1h: {token_data.get('priceChange', {}).get('h1', 'N/A')}%
- Price Change 24h: {token_data.get('priceChange', {}).get('h24', 'N/A')}%

Return JSON only."""

    # ─── Alert Evaluation ───

    ALERT_SYSTEM = """You are a crypto alert evaluator.
Determine if a price alert should trigger based on current market data and alert configuration.

Return ONLY valid JSON:
{
    "should_trigger": <true/false>,
    "reason": "<brief explanation>",
    "action": "buy/sell/notify/none",
    "urgency": "low/medium/high"
}
"""

    def alert_user(self, token_data: dict, alert_config: dict) -> str:
        return f"""Evaluate alert condition:

Token: {token_data.get('name', 'Unknown')} ({token_data.get('symbol', '???')})
Current Price: ${token_data.get('priceUsd', 'N/A')}
Price Change 5m: {token_data.get('priceChange', {}).get('m5', 'N/A')}%
Price Change 1h: {token_data.get('priceChange', {}).get('h1', 'N/A')}%

Alert Config:
- Type: {alert_config.get('alert_type', 'N/A')}
- Threshold: {alert_config.get('threshold', 'N/A')}

Should this alert trigger? Return JSON only."""
