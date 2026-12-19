from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.entities import (
    AllotmentRecord,
    IPO,
    IPOApplication,
    IPOWatchlist,
    PortfolioTransaction,
    User,
)
from app.services.calculation_service import calc_listing_gain_pct, calc_transaction_pnl
from app.services.serializers import serialize_application, serialize_ipo_summary
from app.services.sync_service import get_data_status_summary, sync_provider

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _get_indian_market_status() -> dict:
    ist = ZoneInfo("Asia/Kolkata")
    now_ist = datetime.now(ist)
    is_weekday = now_ist.weekday() < 5
    minute_of_day = now_ist.hour * 60 + now_ist.minute
    is_open = is_weekday and (9 * 60 + 15 <= minute_of_day <= 15 * 60 + 30)
    is_preopen = is_weekday and (9 * 60 <= minute_of_day < 9 * 60 + 15)
    state = "OPEN" if is_open else ("PRE-OPEN" if is_preopen else "CLOSED")
    return {
        "exchange": "NSE / BSE",
        "status": state,
        "timezone": "Asia/Kolkata",
        "timestamp_ist": now_ist.isoformat(),
    }


@router.get("/summary")
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    all_ipos = db.query(IPO).order_by(desc(IPO.open_date)).all()
    watchlisted = {
        r[0]
        for r in db.query(IPOWatchlist.ipo_id).filter(IPOWatchlist.user_id == current_user.id).all()
    }

    upcoming = [i for i in all_ipos if i.status == "UPCOMING"]
    ongoing = [i for i in all_ipos if i.status == "ONGOING"]
    closed = [i for i in all_ipos if i.status == "CLOSED"]
    listed = [i for i in all_ipos if i.status == "LISTED"]

    user_apps = (
        db.query(IPOApplication)
        .options(
            joinedload(IPOApplication.ipo),
            joinedload(IPOApplication.applicant_profile),
            joinedload(IPOApplication.demat_account),
            joinedload(IPOApplication.allotment_record),
        )
        .filter(IPOApplication.user_id == current_user.id)
        .order_by(desc(IPOApplication.application_date))
        .all()
    )

    active_blocked_statuses = {"SUBMITTED", "PENDING", "MANDATE_APPROVED", "MANDATE_PENDING"}
    total_amount_blocked = round(
        sum(a.application_amount for a in user_apps if a.application_status in active_blocked_statuses), 2
    )

    allotment_records = db.query(AllotmentRecord).filter(AllotmentRecord.user_id == current_user.id).all()
    total_allotments = sum(
        1 for r in allotment_records if r.allotment_status in ("ALLOTTED", "PARTIALLY_ALLOTTED")
    )
    successful_apps = sum(
        1 for a in user_apps if a.application_status in ("ALLOTTED", "PARTIALLY_ALLOTTED")
    )

    txs = (
        db.query(PortfolioTransaction)
        .options(joinedload(PortfolioTransaction.ipo))
        .filter(PortfolioTransaction.user_id == current_user.id)
        .all()
    )
    total_listing_pnl = 0.0
    for tx in txs:
        res = calc_transaction_pnl(
            allotted_shares=tx.allotted_shares,
            sold_shares=tx.sold_shares,
            issue_price=tx.issue_price,
            selling_price=tx.selling_price,
            listing_price=tx.listing_price if tx.listing_price is not None else tx.ipo.listing_price,
            current_market_price=tx.ipo.current_market_price,
            brokerage=tx.brokerage,
            taxes_and_charges=tx.taxes_and_charges,
        )
        total_listing_pnl += res.total_pnl

    listing_gains = [
        g
        for g in (
            calc_listing_gain_pct(i.issue_price or i.price_band_max, i.listing_price) for i in listed
        )
        if g is not None
    ]
    avg_listing_gain = round(sum(listing_gains) / len(listing_gains), 2) if listing_gains else None

    # Only include IPOs with REAL GMP values in GMP feed (never invent 0s)
    gmp_feed = [
        serialize_ipo_summary(i, watchlisted)
        for i in sorted(
            [x for x in all_ipos if x.status in ("ONGOING", "UPCOMING", "CLOSED")],
            key=lambda x: (x.current_gmp is not None, x.current_gmp if x.current_gmp is not None else -1e9),
            reverse=True,
        )[:8]
    ]

    sub_feed = [
        serialize_ipo_summary(i, watchlisted)
        for i in sorted(
            [x for x in all_ipos if x.total_subscription is not None or x.status in ("ONGOING", "CLOSED")],
            key=lambda x: (x.total_subscription is not None, x.total_subscription if x.total_subscription is not None else -1),
            reverse=True,
        )[:6]
    ]

    data_status = get_data_status_summary(db)

    return {
        "demo_mode": False,
        "data_status": data_status,
        "market_status": _get_indian_market_status(),
        "cards": {
            "upcoming_ipos": len(upcoming),
            "currently_open_ipos": len(ongoing),
            "total_applications": len(user_apps),
            "total_amount_blocked": total_amount_blocked,
            "total_allotments": max(total_allotments, successful_apps),
            "successful_applications": successful_apps,
            "total_listing_pnl": round(total_listing_pnl, 2),
            "avg_listing_gain_pct": avg_listing_gain,
        },
        "market_overview": {
            "upcoming": len(upcoming),
            "ongoing": len(ongoing),
            "closed": len(closed),
            "listed": len(listed),
        },
        "upcoming_ipos": [serialize_ipo_summary(i, watchlisted) for i in upcoming[:6]],
        "gmp_tracker": gmp_feed,
        "subscription_tracker": sub_feed,
        "recent_applications": [serialize_application(a) for a in user_apps[:8]],
    }


@router.get("/market-status")
def market_status():
    return _get_indian_market_status()


@router.get("/data-status")
def data_status(db: Session = Depends(get_db)):
    return get_data_status_summary(db)


@router.post("/sync")
def trigger_public_sync(db: Session = Depends(get_db)):
    """Rate-limited on-demand live sync (60s upstream cooldown) for all users."""
    log = sync_provider(db, "ipoalerts", force=False, min_cooldown_seconds=60.0)
    return {
        "status": log.status,
        "provider_key": log.provider_key,
        "records_processed": log.records_processed,
        "message": log.message,
        "completed_at": log.completed_at,
        "data_status": get_data_status_summary(db),
    }
