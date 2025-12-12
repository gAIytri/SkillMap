"""
Simple Cost Tracker for Testing

Enable/Disable with TRACK_COSTS environment variable.
Easy to remove when done testing.
"""
import os
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Enable/Disable tracking
TRACK_COSTS = os.getenv("TRACK_COSTS", "true").lower() == "true"

# Pricing per 1K tokens (as of Dec 2024)
PRICING = {
    "gpt-4": {
        "input": 0.03,  # $0.03 per 1K input tokens
        "output": 0.06  # $0.06 per 1K output tokens
    },
    "gpt-3.5-turbo": {
        "input": 0.0015,  # $0.0015 per 1K input tokens
        "output": 0.002   # $0.002 per 1K output tokens
    }
}

# Session tracking
session_costs = {
    "gpt-4": {"input": 0, "output": 0, "cost": 0, "calls": 0},
    "gpt-3.5-turbo": {"input": 0, "output": 0, "cost": 0, "calls": 0},
    "total_cost": 0
}


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate cost for a single API call"""
    if model not in PRICING:
        model = "gpt-4"  # Default to GPT-4 pricing if unknown

    input_cost = (input_tokens / 1000) * PRICING[model]["input"]
    output_cost = (output_tokens / 1000) * PRICING[model]["output"]
    total_cost = input_cost + output_cost

    return total_cost


def track_llm_call(
    model: str,
    operation: str,
    input_tokens: int,
    output_tokens: int
):
    """
    Track a single LLM call and log to console.

    Args:
        model: "gpt-4" or "gpt-3.5-turbo"
        operation: Description like "analyze_jd", "tailor_summary", etc.
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
    """
    if not TRACK_COSTS:
        return

    cost = calculate_cost(model, input_tokens, output_tokens)

    # Update session totals
    if model in session_costs:
        session_costs[model]["input"] += input_tokens
        session_costs[model]["output"] += output_tokens
        session_costs[model]["cost"] += cost
        session_costs[model]["calls"] += 1

    session_costs["total_cost"] += cost

    # Log to console with color
    print(f"\n{'='*80}")
    print(f"💰 LLM CALL TRACKED")
    print(f"{'='*80}")
    print(f"Model:         {model}")
    print(f"Operation:     {operation}")
    print(f"Input tokens:  {input_tokens:,}")
    print(f"Output tokens: {output_tokens:,}")
    print(f"Cost:          ${cost:.4f}")
    print(f"{'='*80}\n")


def log_session_summary():
    """Print session summary to console"""
    if not TRACK_COSTS:
        return

    print(f"\n{'='*80}")
    print(f"📊 SESSION COST SUMMARY")
    print(f"{'='*80}")

    for model in ["gpt-4", "gpt-3.5-turbo"]:
        if session_costs[model]["calls"] > 0:
            print(f"\n{model.upper()}:")
            print(f"  Calls:        {session_costs[model]['calls']}")
            print(f"  Input tokens: {session_costs[model]['input']:,}")
            print(f"  Output tokens: {session_costs[model]['output']:,}")
            print(f"  Cost:         ${session_costs[model]['cost']:.4f}")

    print(f"\n{'─'*80}")
    print(f"TOTAL COST:     ${session_costs['total_cost']:.4f}")
    print(f"{'='*80}\n")


def reset_session():
    """Reset session tracking"""
    global session_costs
    session_costs = {
        "gpt-4": {"input": 0, "output": 0, "cost": 0, "calls": 0},
        "gpt-3.5-turbo": {"input": 0, "output": 0, "cost": 0, "calls": 0},
        "total_cost": 0
    }
    if TRACK_COSTS:
        print("\n✅ Cost tracking reset\n")


# Utility functions for common token estimates (when actual count not available)
def estimate_tokens(text: str) -> int:
    """Rough estimate: ~4 characters per token"""
    return len(text) // 4


def estimate_json_tokens(obj: Dict[str, Any]) -> int:
    """Estimate tokens in a JSON object"""
    import json
    return estimate_tokens(json.dumps(obj))
