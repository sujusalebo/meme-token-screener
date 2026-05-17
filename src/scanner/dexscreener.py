"""
DexScreener API Client

Fetches token data from DexScreener for Base chain.
"""

import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class DexScreenerClient:
    """
    DexScreener API client for token data.

    Endpoints:
    - /tokens/{address} — Get token by address
    - /search?q={query} — Search tokens
    - /token-profiles/latest — Latest token profiles
    """

    def __init__(self, config: dict):
        self.base_url = config.get("base_url", "https://api.dexscreener.com/latest/dex")
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "MemeTokenScreener/1.0",
        })

    def get_token(self, address: str) -> Optional[dict]:
        """
        Get token data by contract address.

        Args:
            address: Token contract address

        Returns:
            Token data dict or None
        """
        try:
            response = self.session.get(
                f"{self.base_url}/tokens/{address}",
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()

            pairs = data.get("pairs", [])
            if not pairs:
                return None

            # Filter for Base chain pairs
            base_pairs = [p for p in pairs if p.get("chainId") == "base"]
            if not base_pairs:
                base_pairs = pairs  # Fallback to any chain

            # Return the pair with highest liquidity
            best_pair = max(base_pairs, key=lambda p: p.get("liquidity", {}).get("usd", 0))

            return best_pair

        except Exception as e:
            logger.error(f"Failed to get token {address}: {e}")
            return None

    def search(self, query: str, chain: str = "base") -> list[dict]:
        """
        Search for tokens.

        Args:
            query: Search query
            chain: Chain filter (default: base)

        Returns:
            List of token data dicts
        """
        try:
            response = self.session.get(
                f"{self.base_url}/search",
                params={"q": query},
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()

            pairs = data.get("pairs", [])

            # Filter for chain
            if chain:
                pairs = [p for p in pairs if p.get("chainId") == chain]

            # Sort by liquidity
            pairs.sort(key=lambda p: p.get("liquidity", {}).get("usd", 0), reverse=True)

            return pairs[:20]  # Top 20 results

        except Exception as e:
            logger.error(f"Search failed for '{query}': {e}")
            return []

    def get_trending(self, chain: str = "base") -> list[dict]:
        """
        Get trending tokens on a chain.

        Uses token-profiles/latest as proxy for trending.

        Returns:
            List of trending token data
        """
        try:
            response = self.session.get(
                "https://api.dexscreener.com/token-profiles/latest/v1",
                timeout=10,
            )
            response.raise_for_status()
            profiles = response.json()

            # Get detailed data for each profile
            trending = []
            for profile in profiles[:10]:  # Limit to top 10
                if profile.get("chainId") != chain:
                    continue

                token_data = self.get_token(profile.get("tokenAddress"))
                if token_data:
                    trending.append(token_data)

            return trending

        except Exception as e:
            logger.error(f"Failed to get trending: {e}")
            return []

    def get_new_pairs(self, chain: str = "base", limit: int = 20) -> list[dict]:
        """
        Get newest token pairs on a chain.

        Returns:
            List of new pair data
        """
        try:
            response = self.session.get(
                "https://api.dexscreener.com/latest/dex/pairs/{chain}".format(chain=chain),
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()

            pairs = data.get("pairs", [])
            # Sort by creation date (newest first)
            pairs.sort(key=lambda p: p.get("pairCreatedAt", 0), reverse=True)

            return pairs[:limit]

        except Exception as e:
            logger.error(f"Failed to get new pairs: {e}")
            return []
