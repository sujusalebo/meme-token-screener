"""
LLM Agent

Core reasoning engine that analyzes tokens using LLM calls.
Every call is tracked for token usage and cost.
"""

import json
import logging
import time
from typing import Optional

import requests

from src.llm.prompts import Prompts
from src.llm.token_tracker import TokenTracker
from src.llm.cost_calculator import CostCalculator

logger = logging.getLogger(__name__)


class LLMAgent:
    """
    LLM-powered token analysis agent.

    Handles:
    - Token risk scoring (0-100)
    - Narrative strength analysis
    - Contract safety review
    - Buy/sell reasoning
    - Alert evaluation

    Every LLM call is tracked with prompt/completion tokens and cost.
    """

    def __init__(self, config: dict, token_tracker: TokenTracker):
        self.api_key = config["api_key"]
        self.api_base = config["api_base"].rstrip("/")
        self.model = config["model"]
        self.max_tokens = config["max_tokens"]
        self.temperature = config["temperature"]

        self.tracker = token_tracker
        self.cost_calc = CostCalculator()
        self.prompts = Prompts()

    def _call_llm(self, system_prompt: str, user_prompt: str,
                  operation: str, token_address: str = None,
                  session_id: str = None) -> dict:
        """
        Make an LLM API call with full token tracking.

        Returns:
            Dict with 'content', 'usage', 'cost', 'latency_ms'
        """
        start_time = time.time()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }

        try:
            response = requests.post(
                f"{self.api_base}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()

            latency_ms = int((time.time() - start_time) * 1000)

            # Extract usage
            usage = data.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            content = data["choices"][0]["message"]["content"]

            # Calculate cost
            cost = self.cost_calc.calculate(
                model=self.model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )

            # Track usage
            self.tracker.log(
                operation=operation,
                model=self.model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost_usd=cost,
                latency_ms=latency_ms,
                token_address=token_address,
                session_id=session_id,
            )

            return {
                "content": content,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
                "cost_usd": cost,
                "latency_ms": latency_ms,
                "model": self.model,
            }

        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return {
                "content": None,
                "error": str(e),
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "cost_usd": 0,
                "latency_ms": int((time.time() - start_time) * 1000),
                "model": self.model,
            }

    def screen_token(self, token_data: dict, session_id: str = None) -> dict:
        """
        Full token screening with multi-dimensional analysis.

        Args:
            token_data: Token data from DexScreener
            session_id: Optional session ID for tracking

        Returns:
            Dict with score, breakdown, summary, and usage stats
        """
        address = token_data.get("address", "unknown")
        logger.info(f"Screening token: {address}")

        # Step 1: Risk scoring
        risk_result = self._call_llm(
            system_prompt=self.prompts.RISK_SCORING_SYSTEM,
            user_prompt=self.prompts.risk_scoring_user(token_data),
            operation="screen_risk",
            token_address=address,
            session_id=session_id,
        )

        # Step 2: Narrative analysis
        narrative_result = self._call_llm(
            system_prompt=self.prompts.NARRATIVE_SYSTEM,
            user_prompt=self.prompts.narrative_user(token_data),
            operation="screen_narrative",
            token_address=address,
            session_id=session_id,
        )

        # Step 3: Contract analysis
        contract_result = self._call_llm(
            system_prompt=self.prompts.CONTRACT_SYSTEM,
            user_prompt=self.prompts.contract_user(token_data),
            operation="screen_contract",
            token_address=address,
            session_id=session_id,
        )

        # Parse results
        risk_data = self._parse_json(risk_result.get("content", "{}"))
        narrative_data = self._parse_json(narrative_result.get("content", "{}"))
        contract_data = self._parse_json(contract_result.get("content", "{}"))

        # Calculate weighted score
        scores = {
            "liquidity": risk_data.get("liquidity_score", 50),
            "holders": risk_data.get("holder_score", 50),
            "contract": contract_data.get("safety_score", 50),
            "social": narrative_data.get("social_score", 50),
            "narrative": narrative_data.get("narrative_score", 50),
        }

        weights = {
            "liquidity": 0.25,
            "holders": 0.20,
            "contract": 0.25,
            "social": 0.15,
            "narrative": 0.15,
        }

        final_score = sum(scores[k] * weights[k] for k in scores)
        final_score = int(min(100, max(0, final_score)))

        # Determine risk level
        if final_score >= 80:
            risk_level = "LOW"
        elif final_score >= 60:
            risk_level = "MODERATE"
        elif final_score >= 40:
            risk_level = "HIGH"
        elif final_score >= 20:
            risk_level = "VERY HIGH"
        else:
            risk_level = "EXTREME"

        # Aggregate usage
        total_prompt = (risk_result["prompt_tokens"] + narrative_result["prompt_tokens"] +
                       contract_result["prompt_tokens"])
        total_completion = (risk_result["completion_tokens"] + narrative_result["completion_tokens"] +
                          contract_result["completion_tokens"])
        total_cost = (risk_result["cost_usd"] + narrative_result["cost_usd"] +
                     contract_result["cost_usd"])
        total_latency = (risk_result["latency_ms"] + narrative_result["latency_ms"] +
                        contract_result["latency_ms"])

        # Generate summary
        summary = self._generate_summary(token_data, scores, final_score, risk_level,
                                         risk_data, narrative_data, contract_data,
                                         session_id=session_id)

        return {
            "address": address,
            "name": token_data.get("name", "Unknown"),
            "symbol": token_data.get("symbol", "???"),
            "score": final_score,
            "risk_level": risk_level,
            "scores": scores,
            "risk_data": risk_data,
            "narrative_data": narrative_data,
            "contract_data": contract_data,
            "summary": summary["content"],
            "usage": {
                "llm_calls": 4,
                "prompt_tokens": total_prompt + summary["prompt_tokens"],
                "completion_tokens": total_completion + summary["completion_tokens"],
                "total_tokens": total_prompt + total_completion + summary["total_tokens"],
                "cost_usd": total_cost + summary["cost_usd"],
                "latency_ms": total_latency + summary["latency_ms"],
                "model": self.model,
                "breakdown": {
                    "risk_scoring": {"tokens": risk_result["total_tokens"], "cost": risk_result["cost_usd"]},
                    "narrative": {"tokens": narrative_result["total_tokens"], "cost": narrative_result["cost_usd"]},
                    "contract": {"tokens": contract_result["total_tokens"], "cost": contract_result["cost_usd"]},
                    "summary": {"tokens": summary["total_tokens"], "cost": summary["cost_usd"]},
                },
            },
        }

    def _generate_summary(self, token_data: dict, scores: dict,
                          final_score: int, risk_level: str,
                          risk_data: dict, narrative_data: dict,
                          contract_data: dict, session_id: str = None) -> dict:
        """Generate a human-readable summary of the analysis."""
        summary_prompt = f"""
Token: {token_data.get('name', 'Unknown')} ({token_data.get('symbol', '???')})
Address: {token_data.get('address', 'N/A')}
Chain: Base

Scores:
- Liquidity Safety: {scores['liquidity']}/100
- Holder Distribution: {scores['holders']}/100
- Contract Safety: {scores['contract']}/100
- Social Signal: {scores['social']}/100
- Narrative Strength: {scores['narrative']}/100
- FINAL SCORE: {final_score}/100 ({risk_level})

Risk Analysis: {json.dumps(risk_data, indent=2)}
Narrative Analysis: {json.dumps(narrative_data, indent=2)}
Contract Analysis: {json.dumps(contract_data, indent=2)}

Write a concise 2-3 sentence summary for a crypto trader. Include the key signal (buy/caution/avoid) and the most important factor.
"""
        return self._call_llm(
            system_prompt="You are a concise crypto analyst. Write brief, actionable summaries.",
            user_prompt=summary_prompt,
            operation="screen_summary",
            token_address=token_data.get("address"),
            session_id=session_id,
        )

    def rugcheck(self, token_data: dict, session_id: str = None) -> dict:
        """Deep contract analysis for rug/honeypot detection."""
        address = token_data.get("address", "unknown")

        result = self._call_llm(
            system_prompt=self.prompts.RUGCHECK_SYSTEM,
            user_prompt=self.prompts.rugcheck_user(token_data),
            operation="rugcheck",
            token_address=address,
            session_id=session_id,
        )

        analysis = self._parse_json(result.get("content", "{}"))

        return {
            "address": address,
            "name": token_data.get("name", "Unknown"),
            "symbol": token_data.get("symbol", "???"),
            "is_honeypot": analysis.get("is_honeypot", False),
            "risk_factors": analysis.get("risk_factors", []),
            "safe_factors": analysis.get("safe_factors", []),
            "verdict": analysis.get("verdict", "UNKNOWN"),
            "confidence": analysis.get("confidence", 0),
            "summary": analysis.get("summary", ""),
            "usage": {
                "prompt_tokens": result["prompt_tokens"],
                "completion_tokens": result["completion_tokens"],
                "total_tokens": result["total_tokens"],
                "cost_usd": result["cost_usd"],
                "latency_ms": result["latency_ms"],
            },
        }

    def evaluate_alert(self, token_data: dict, alert_config: dict,
                       session_id: str = None) -> dict:
        """Evaluate whether an alert should trigger."""
        result = self._call_llm(
            system_prompt=self.prompts.ALERT_SYSTEM,
            user_prompt=self.prompts.alert_user(token_data, alert_config),
            operation="alert_check",
            token_address=token_data.get("address"),
            session_id=session_id,
        )

        evaluation = self._parse_json(result.get("content", "{}"))

        return {
            "should_trigger": evaluation.get("should_trigger", False),
            "reason": evaluation.get("reason", ""),
            "action": evaluation.get("action", "none"),
            "usage": {
                "prompt_tokens": result["prompt_tokens"],
                "completion_tokens": result["completion_tokens"],
                "total_tokens": result["total_tokens"],
                "cost_usd": result["cost_usd"],
            },
        }

    def _parse_json(self, text: str) -> dict:
        """Parse JSON from LLM response, handling markdown code blocks."""
        if not text:
            return {}

        # Try to extract JSON from markdown code blocks
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]

        text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON object in the text
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(text[start:end])
                except json.JSONDecodeError:
                    pass
            return {}
