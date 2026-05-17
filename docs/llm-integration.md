# LLM Integration Details

## Architecture

The LLM agent is the core reasoning engine. Every token analysis
flows through the agent, which makes multiple LLM calls and tracks
token usage for each.

## Call Flow

```
User Request → Scanner → LLM Agent → [Multiple LLM Calls] → Response
                                    ↓
                            Token Tracker → Database
```

## Analysis Pipeline

### Token Screening (4 LLM calls)

1. **Risk Scoring** (~1,000 tokens)
   - Analyzes liquidity depth and stability
   - Evaluates holder distribution
   - Checks volume/liquidity ratio

2. **Narrative Analysis** (~700 tokens)
   - Identifies meme narrative type
   - Assesses virality potential
   - Evaluates social signals

3. **Contract Safety** (~1,700 tokens)
   - Detects honeypot indicators
   - Checks for suspicious patterns
   - Evaluates pair age and activity

4. **Summary Generation** (~500 tokens)
   - Combines all analysis results
   - Generates actionable recommendation
   - Provides key signal (buy/caution/avoid)

**Total per screen: ~3,900 tokens / $0.004**

### Rugcheck (1 LLM call)

Single comprehensive analysis (~2,000 tokens / $0.002):
- Deep contract pattern analysis
- Multi-factor risk assessment
- Confidence-weighted verdict

## Prompt Design

Prompts are structured for consistent JSON output:

```python
# System prompt defines the role and output format
system_prompt = """You are a DeFi risk analyst...
Return ONLY valid JSON with this structure:
{
    "liquidity_score": <0-100>,
    ...
}"""

# User prompt provides the token data
user_prompt = f"""Analyze this token:
Token: {name} ({symbol})
Address: {address}
...
Return JSON only."""
```

## Error Handling

- JSON parse failures → retry with simplified prompt
- API timeouts → return cached result if available
- Rate limits → exponential backoff
- All errors logged with context

## Model Selection

Configure in `.env`:
```bash
LLM_MODEL=gpt-4o-mini        # Fast, cheap
LLM_MODEL=gpt-4o             # Higher quality
LLM_MODEL=mimo-v2.5          # Xiaomi MiMo
LLM_MODEL=deepseek-chat      # DeepSeek
```

Cost comparison for 100 analyses/day:
- gpt-4o-mini: $0.40/day
- gpt-4o: $5.00/day
- mimo-v2.5: $0.30/day
- deepseek-chat: $0.28/day
