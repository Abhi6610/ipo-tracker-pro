import pytest

from app.core.security import mask_demat, mask_pan, mask_upi, validate_pan_format
from app.services.calculation_service import (
    calc_application_amount,
    calc_gmp_metrics,
    calc_listing_gain_pct,
    calc_min_investment,
    calc_transaction_pnl,
)


def test_min_investment_and_application_amount():
    assert calc_min_investment(442.0, 34) == 15028.0
    shares, amount = calc_application_amount(2, 34, 442.0)
    assert shares == 68
    assert amount == 30056.0


def test_gmp_metrics_positive_negative_unchanged():
    pos = calc_gmp_metrics(500.0, 100.0, 80.0, lot_size=35)
    assert pos["gmp_change"] == 20.0
    assert pos["estimated_listing_price"] == 600.0
    assert pos["gmp_percent"] == 20.0
    assert pos["estimated_lot_profit"] == 3500.0
    assert pos["direction"] == "positive"

    no_lot = calc_gmp_metrics(500.0, 100.0, 80.0)
    assert no_lot["estimated_lot_profit"] is None

    neg = calc_gmp_metrics(500.0, -25.0, -10.0, lot_size=40)
    assert neg["gmp_change"] == -15.0
    assert neg["estimated_listing_price"] == 475.0
    assert neg["estimated_lot_profit"] == -1000.0
    assert neg["direction"] == "negative"

    flat = calc_gmp_metrics(500.0, 40.0, 40.0)
    assert flat["gmp_change"] == 0.0
    assert flat["direction"] == "unchanged"


def test_listing_gain_pct():
    assert calc_listing_gain_pct(500.0, 625.0) == 25.0
    assert calc_listing_gain_pct(200.0, 180.0) == -10.0
    assert calc_listing_gain_pct(200.0, None) is None


def test_portfolio_full_sell_with_charges():
    pnl = calc_transaction_pnl(
        allotted_shares=29,
        sold_shares=29,
        issue_price=505.0,
        selling_price=694.0,
        listing_price=682.0,
        current_market_price=724.5,
        brokerage=20.0,
        taxes_and_charges=38.5,
    )
    assert pnl.remaining_shares == 0
    assert pnl.gross_investment == 14645.0
    assert pnl.cost_of_sold == 14645.0
    assert pnl.gross_sale_value == 20126.0
    assert pnl.gross_pnl == 5481.0
    assert pnl.total_charges == 58.5
    assert pnl.net_realized_pnl == 5422.5
    assert pnl.unrealized_pnl == 0.0
    assert pnl.total_pnl == 5422.5
    assert pnl.listing_gain_pct == 35.05


def test_portfolio_partial_sell_and_unrealized_gain():
    pnl = calc_transaction_pnl(
        allotted_shares=29,
        sold_shares=15,
        issue_price=505.0,
        selling_price=710.0,
        listing_price=682.0,
        current_market_price=724.5,
        brokerage=20.0,
        taxes_and_charges=24.0,
    )
    assert pnl.remaining_shares == 14
    assert pnl.gross_investment == 14645.0
    assert pnl.cost_of_sold == 7575.0
    assert pnl.gross_sale_value == 10650.0
    assert pnl.gross_pnl == 3075.0
    assert pnl.net_realized_pnl == 3031.0
    # 14 * (724.5 - 505.0) = 14 * 219.5 = 3073.0
    assert pnl.unrealized_pnl == 3073.0
    assert pnl.total_pnl == 6104.0


def test_portfolio_validation_errors():
    with pytest.raises(ValueError):
        calc_transaction_pnl(10, 12, 100.0, 120.0, 120.0, 120.0)
    with pytest.raises(ValueError):
        calc_transaction_pnl(10, 0, -5.0, None, None, None)


def test_masking_helpers():
    assert validate_pan_format("ABCDE1234F") is True
    assert validate_pan_format("12345ABCDE") is False
    assert mask_pan("ABCDE1234F") == "ABCDE****F"
    assert mask_demat("1208160098765432") == "1208********5432"
    assert mask_upi("aarav.mehta@okaxis") == "aa******@okaxis"
