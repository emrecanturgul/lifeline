import logging
from decimal import Decimal

logger = logging.getLogger(__name__)

# usd per 1M tokens (input, output). anthropic first-party rates, checked 2026-12-07.
# haiku 5.5 rate is for prompts up to 100k tokens; ours stay far below that.
PRICES: dict[str, tuple[Decimal, Decimal]] = {
    "claude-opus-5-5": (Decimal("4.00"), Decimal("20.00")),
    "claude-sonnet-5-5": (Decimal("2.00"), Decimal("10.00")),
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50")),
}

MILLION = Decimal(1_000_000)


def cost_usd(model: str, tokens_in: int, tokens_out: int) -> Decimal:
    price = PRICES.get(model)
    if price is None:
        logger.warning("no price for model %s; cost recorded as 0", model)
        return Decimal(0)
    price_in, price_out = price
    total = (tokens_in * price_in + tokens_out * price_out) / MILLION
    return total.quantize(Decimal("0.000001"))
