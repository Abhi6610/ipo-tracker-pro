from datetime import date

from app.core.config import get_settings
from app.database.bootstrap import bootstrap_reference_data
from app.models.entities import IPO, IPOSubscriptionHistory
from app.services.calculation_service import calc_gmp_metrics
from app.services.sync_service import _upsert_real_ipo, validate_normalized_ipo
from app.tests.conftest import TEST_USER_EMAIL, TEST_USER_PASSWORD, get_auth_headers


def test_gmp_unavailable_returns_none_not_zero():
    m = calc_gmp_metrics(425.0, None, None)
    assert m["gmp_change"] is None
    assert m["gmp_percent"] is None
    assert m["estimated_listing_price"] is None
    assert m["direction"] == "unavailable"


def test_sync_validation_rules():
    ok, err = validate_normalized_ipo(
        {
            "company_name": "Valid Ltd",
            "category": "MAINBOARD",
            "status": "ONGOING",
            "price_band_min": 100.0,
            "price_band_max": 110.0,
            "open_date": date(2026, 12, 17),
            "close_date": date(2026, 12, 21),
            "total_subscription": 1.5,
        }
    )
    assert ok is True and err is None

    # Reversed price band rejected
    ok, _ = validate_normalized_ipo(
        {"company_name": "Bad Price", "category": "MAINBOARD", "status": "UPCOMING", "price_band_min": 200.0, "price_band_max": 100.0}
    )
    assert ok is False

    # Reversed dates rejected
    ok, _ = validate_normalized_ipo(
        {
            "company_name": "Bad Dates",
            "category": "MAINBOARD",
            "status": "UPCOMING",
            "open_date": date(2026, 12, 22),
            "close_date": date(2026, 12, 20),
        }
    )
    assert ok is False

    # Negative subscription rejected
    ok, _ = validate_normalized_ipo(
        {"company_name": "Bad Sub", "category": "MAINBOARD", "status": "ONGOING", "total_subscription": -1.2}
    )
    assert ok is False


def test_append_only_subscription_history(test_db):
    from datetime import datetime, timezone

    rec1 = {
        "external_id": "test:101",
        "slug": "append-test",
        "company_name": "Append Test Ltd",
        "ipo_name": "Append Test IPO",
        "logo_initials": "AT",
        "logo_color": "#2563EB",
        "category": "MAINBOARD",
        "status": "ONGOING",
        "industry": "Public Issue",
        "description": "Test record",
        "data_source": "IPOAlerts.in",
        "total_subscription": 1.25,
        "subscription_updated_at": datetime(2026, 12, 18, 10, 0, tzinfo=timezone.utc),
    }
    rec2 = dict(rec1, total_subscription=2.50, subscription_updated_at=datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc))
    ipo1, outcome1 = _upsert_real_ipo(test_db, rec1, datetime.now(timezone.utc))
    assert outcome1 == "created"
    ipo2, outcome2 = _upsert_real_ipo(test_db, rec2, datetime.now(timezone.utc))
    assert outcome2 == "updated"
    assert ipo1.id == ipo2.id
    hist = test_db.query(IPOSubscriptionHistory).filter(IPOSubscriptionHistory.ipo_id == ipo1.id).all()
    assert len(hist) == 2
    assert sorted([h.total for h in hist]) == [1.25, 2.50]


def test_bootstrap_creates_zero_fake_ipos(test_db):
    # Clear IPOs and re-run production bootstrap -> must remain 0 fake IPOs
    test_db.query(IPO).delete()
    test_db.commit()
    bootstrap_reference_data(test_db)
    assert test_db.query(IPO).count() == 0
