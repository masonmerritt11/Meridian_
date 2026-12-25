"""Round-trip trading fees as a fraction of contract notional, per asset.

Measured from the account's own closed Coinbase positions when there are any; otherwise the defaults below, which are
what this account actually paid in Nov-Dec 2026 (for example about $5.40 per gold contract, round trip).
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from meridian.db.models import Instrument, Position

DEFAULT_FEE_RATES: dict[str, float] = {
    "GOLD": 0.00146, "SILVER": 0.0015, "OIL": 0.0017, "BTC": 0.0018, "ETH": 0.0030, "XRP": 0.0023}
FALLBACK_RATE = 0.0025


def fee_rates(s: Session) -> dict[str, float]:
    fees: dict[str, float] = {}
    notional: dict[str, float] = {}
    q = (select(Position, Instrument.asset).join(Instrument, Instrument.id == Position.instrument_id)
         .where(Position.status == "CLOSED", Position.source == "COINBASE", Position.fees > 0))
    for p, asset in s.execute(q).all():
        if p.exit_price is None:
            continue
        mid = (float(p.entry_price) + float(p.exit_price)) / 2
        fees[asset] = fees.get(asset, 0.0) + float(p.fees)
        notional[asset] = notional.get(asset, 0.0) + mid * float(p.quantity) * float(p.contract_size)
    return {**DEFAULT_FEE_RATES, **{a: fees[a] / notional[a] for a in fees if notional[a] > 0}}
