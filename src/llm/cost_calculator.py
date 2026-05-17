"""
LLM Cost Calculator

Calculates estimated cost per API call based on model pricing.
Supports multiple providers and models.
"""

# Pricing per 1M tokens (USD)
MODEL_PRICING = {
    # OpenAI
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4-turbo": {"input": 10.00, "output": 30.00},
    "gpt-4": {"input": 30.00, "output": 60.00},
    "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},

    # Anthropic
    "claude-3.5-sonnet": {"input": 3.00, "output": 15.00},
    "claude-3-haiku": {"input": 0.25, "output": 1.25},

    # DeepSeek
    "deepseek-chat": {"input": 0.14, "output": 0.28},
    "deepseek-reasoner": {"input": 0.55, "output": 2.19},

    # Xiaomi MiMo
    "mimo-v2.5": {"input": 0.10, "output": 0.40},
    "mimo-v2.5-pro": {"input": 0.20, "output": 0.80},

    # Default fallback
    "default": {"input": 0.50, "output": 1.50},
}


class CostCalculator:
    """Calculate LLM API call costs."""

    def __init__(self, custom_pricing: dict = None):
        self.pricing = MODEL_PRICING.copy()
        if custom_pricing:
            self.pricing.update(custom_pricing)

    def calculate(self, model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """
        Calculate cost for an API call.

        Args:
            model: Model name (e.g., 'gpt-4o-mini')
            prompt_tokens: Number of input/prompt tokens
            completion_tokens: Number of output/completion tokens

        Returns:
            Estimated cost in USD
        """
        # Find pricing (try exact match, then prefix match, then default)
        pricing = self.pricing.get(model)
        if not pricing:
            # Try prefix match (e.g., 'gpt-4o-mini-2024-07-18' -> 'gpt-4o-mini')
            for key in self.pricing:
                if model.startswith(key):
                    pricing = self.pricing[key]
                    break
        if not pricing:
            pricing = self.pricing["default"]

        # Calculate cost (pricing is per 1M tokens)
        input_cost = (prompt_tokens / 1_000_000) * pricing["input"]
        output_cost = (completion_tokens / 1_000_000) * pricing["output"]

        return round(input_cost + output_cost, 6)

    def get_pricing(self, model: str) -> dict:
        """Get pricing for a specific model."""
        return self.pricing.get(model, self.pricing["default"])

    def estimate_cost(self, model: str, estimated_prompt: int,
                      estimated_completion: int) -> dict:
        """Estimate cost before making a call."""
        cost = self.calculate(model, estimated_prompt, estimated_completion)
        pricing = self.get_pricing(model)

        return {
            "model": model,
            "estimated_prompt_tokens": estimated_prompt,
            "estimated_completion_tokens": estimated_completion,
            "estimated_cost_usd": cost,
            "pricing": pricing,
        }
