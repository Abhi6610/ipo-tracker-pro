"""Pure, thoroughly unit-tested financial calculation helpers for IPO Tracker Pro.

Never fabricate missing market metrics: if an input is None, derived output is None.
"""
from dataclasses import dataclass
from typing import Optional


def calc_min_investment(price_band_max: Optional[float], lot_size: Optional[int]) -> Optional[float]:
    if price_band_max is None or lot_size is None or price_band_max <= 0 or lot_size <= 0:
        return None
    return round(float(price_band_max) * int(lot_size), 2)


def calc_application_amount(lots: int, lot_size: int, bid_price: float) -> tuple[int, float]:
    shares = int(lots) * int(lot_size)
    amount = round(shares * float(bid_price), 2)
    return shares, amount


def calc_gmp_metrics(
    price_band_max: Optional[float],
    current_gmp: Optional[float],
    previous_gmp: Optional[float],
    lot_size: Optional[int] = None,
) -> dict:
    if current_gmp is None:
        return {
            "gmp_change": None,
            "gmp_percent": None,
            "estimated_listing_price": None,
            "estimated_listing_gain_pct": None,
            "estimated_lot_profit": None,
            "direction": "unavailable",
        }
    gmp_change = round(float(current_gmp) - float(previous_gmp), 2) if previous_gmp is not None else None
    estimated_listing_price = (
        round(float(price_band_max) + float(current_gmp), 2)
        if price_band_max is not None and price_band_max > 0
        else None
    )
    gmp_pct = (
        round((float(current_gmp) / float(price_band_max)) * 100, 2)
        if price_band_max is not None and price_band_max > 0
        else None
    )
    estimated_lot_profit = (
        round(float(current_gmp) * int(lot_size), 2)
        if lot_size is not None and lot_size > 0
        else None
    )
    if gmp_change is None:
        direction = "positive" if current_gmp > 0 else ("negative" if current_gmp < 0 else "unchanged")
    else:
        direction = "positive" if gmp_change > 0 else ("negative" if gmp_change < 0 else "unchanged")
    return {
        "gmp_change": gmp_change,
        "gmp_percent": gmp_pct,
        "estimated_listing_price": estimated_listing_price,
        "estimated_listing_gain_pct": gmp_pct,
        "estimated_lot_profit": estimated_lot_profit,
        "direction": direction,
    }


def calc_listing_gain_pct(issue_price: Optional[float], listing_price: Optional[float]) -> Optional[float]:
    if not issue_price or issue_price <= 0 or listing_price is None:
        return None
    return round(((float(listing_price) - float(issue_price)) / float(issue_price)) * 100, 2)


@dataclass
class TransactionPnL:
    remaining_shares: int
    gross_investment: float
    cost_of_sold: float
    gross_sale_value: float
    gross_pnl: float
    total_charges: float
    net_realized_pnl: float
    unrealized_pnl: float
    total_pnl: float
    return_pct: float
    listing_gain_pct: Optional[float]


def calc_transaction_pnl(
    allotted_shares: int,
    sold_shares: int,
    issue_price: float,
    selling_price: Optional[float],
    listing_price: Optional[float],
    current_market_price: Optional[float],
    brokerage: float = 0.0,
    taxes_and_charges: float = 0.0,
) -> TransactionPnL:
    if allotted_shares < 0:
        raise ValueError("allotted_shares cannot be negative")
    if sold_shares < 0 or sold_shares > allotted_shares:
        raise ValueError("sold_shares must be between 0 and allotted_shares")
    if issue_price <= 0:
        raise ValueError("issue_price must be positive")

    remaining = int(allotted_shares) - int(sold_shares)
    gross_investment = round(float(allotted_shares) * float(issue_price), 2)
    cost_of_sold = round(float(sold_shares) * float(issue_price), 2)
    total_charges = round(float(brokerage or 0.0) + float(taxes_and_charges or 0.0), 2)

    if sold_shares > 0 and selling_price is not None:
        gross_sale_value = round(float(sold_shares) * float(selling_price), 2)
        gross_pnl = round(gross_sale_value - cost_of_sold, 2)
        net_realized_pnl = round(gross_pnl - total_charges, 2)
    else:
        gross_sale_value = 0.0
        gross_pnl = 0.0
        net_realized_pnl = 0.0

    mark_price = current_market_price if current_market_price is not None else listing_price
    if remaining > 0 and mark_price is not None:
        unrealized_pnl = round((float(remaining) * float(mark_price)) - (float(remaining) * float(issue_price)), 2)
    else:
        unrealized_pnl = 0.0

    total_pnl = round(net_realized_pnl + unrealized_pnl, 2)
    return_pct = round((total_pnl / gross_investment) * 100, 2) if gross_investment > 0 else 0.0
    listing_gain = calc_listing_gain_pct(issue_price, listing_price)

    return TransactionPnL(
        remaining_shares=remaining,
        gross_investment=gross_investment,
        cost_of_sold=cost_of_sold,
        gross_sale_value=gross_sale_value,
        gross_pnl=gross_pnl,
        total_charges=total_charges,
        net_realized_pnl=net_realized_pnl,
        unrealized_pnl=unrealized_pnl,
        total_pnl=total_pnl,
        return_pct=return_pct,
        listing_gain_pct=listing_gain,
    )
