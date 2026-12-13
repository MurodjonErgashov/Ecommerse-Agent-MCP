"""Rough cost of one response, for the cost limit. USD per 1M tokens.

Prices from developers.openai.com/api/docs/pricing (read 2026-12-13). Check them again
before relying on the cost numbers.
"""
#       model:          input, cached input, cache write, output
PRICES = {
    "gpt-6.3-astra": (8.00, 0.40, 10.00, 40.00),
    "gpt-6.2-sol": (2.00, 0.10, 2.50, 10.00),
    "gpt-6.1-terra": (1.00, 0.05, 1.25, 5.00),
    "gpt-6-luna": (0.10, 0.01, 0.125, 0.50),
}


def cost_usd(model: str, usage) -> float:
    # Unknown model: assume the most expensive listed, so the limit stays safe.
    price_in, price_read, price_write, price_out = PRICES.get(model, PRICES["gpt-6.3-astra"])
    details = usage.input_tokens_details
    cached = details.cached_tokens or 0
    written = getattr(details, "cache_write_tokens", 0) or 0
    fresh = usage.input_tokens - cached - written  # input_tokens includes both
    return (
        fresh * price_in + cached * price_read + written * price_write
        + usage.output_tokens * price_out
    ) / 1_000_000
