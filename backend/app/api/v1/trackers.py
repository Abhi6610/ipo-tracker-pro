from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_optional_user
from app.database.session import get_db
from app.models.entities import IPO, IPOWatchlist, User
from app.services.serializers import serialize_ipo_summary
from app.services.sync_service import get_data_status_summary

router = APIRouter(tags=["GMP & Subscription Trackers"])

_STATUS_SORT_ORDER = {"ONGOING": 0, "UPCOMING": 1, "CLOSED": 2, "LISTED": 3}


@router.get("/gmp")
def list_gmp_tracker(
    status: Optional[str] = Query(None, pattern="^(UPCOMING|ONGOING|CLOSED|LISTED)$"),
    category: Optional[str] = Query(None, pattern="^(MAINBOARD|SME)$"),
    watchlist_only: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    watchlisted = set()
    if current_user:
        watchlisted = {
            r[0] for r in db.query(IPOWatchlist.ipo_id).filter(IPOWatchlist.user_id == current_user.id).all()
        }

    q = db.query(IPO).options(joinedload(IPO.gmp_history))
    if status:
        q = q.filter(IPO.status == status)
    if category:
        q = q.filter(IPO.category == category)
    if watchlist_only:
        if not watchlisted:
            return {
                "disclaimer": "Grey Market Premium (GMP) is unofficial, unregulated, and speculative. It does not guarantee listing price or actual market performance.",
                "gmp_available_count": 0,
                "data_status": get_data_status_summary(db),
                "items": [],
            }
        q = q.filter(IPO.id.in_(list(watchlisted)))

    ipos = q.order_by(desc(IPO.current_gmp).nullslast(), desc(IPO.open_date).nullslast()).all()
    # Keep live GMP rows first, then order remaining IPOs by actionability: ONGOING -> UPCOMING -> CLOSED -> LISTED
    ipos.sort(
        key=lambda x: (
            0 if x.current_gmp is not None else 1,
            -(x.current_gmp if x.current_gmp is not None else 0.0),
            _STATUS_SORT_ORDER.get(x.status, 9),
            -(x.open_date.toordinal() if x.open_date else 0),
        )
    )
    items = []
    available = 0
    for ipo in ipos:
        if ipo.current_gmp is not None:
            available += 1
        summary = serialize_ipo_summary(ipo, watchlisted)
        summary["gmp_history"] = [
            {
                "id": h.id,
                "gmp_value": h.gmp_value,
                "kostak_rate": h.kostak_rate,
                "subject_to_sauda": h.subject_to_sauda,
                "source": h.source,
                "recorded_at": h.recorded_at,
            }
            for h in ipo.gmp_history
        ]
        items.append(summary)

    return {
        "disclaimer": "Grey Market Premium (GMP) is unofficial, unregulated, and speculative. It does not guarantee listing price or actual market performance.",
        "gmp_available_count": available,
        "unavailable_message": (
            "GMP data currently unavailable. Configure IPOALERTS_API_KEY and IPOALERTS_ENABLE_GMP=true (Pro GMP addon) or enter verified records in Admin."
            if available == 0
            else None
        ),
        "data_status": get_data_status_summary(db),
        "items": items,
    }


@router.get("/subscriptions")
def list_subscription_tracker(
    status: Optional[str] = Query(None, pattern="^(UPCOMING|ONGOING|CLOSED|LISTED)$"),
    category: Optional[str] = Query(None, pattern="^(MAINBOARD|SME)$"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    watchlisted = set()
    if current_user:
        watchlisted = {
            r[0] for r in db.query(IPOWatchlist.ipo_id).filter(IPOWatchlist.user_id == current_user.id).all()
        }

    q = db.query(IPO).options(joinedload(IPO.subscription_history))
    if status:
        q = q.filter(IPO.status == status)
    if category:
        q = q.filter(IPO.category == category)

    ipos = q.order_by(desc(IPO.total_subscription).nullslast(), desc(IPO.open_date).nullslast()).all()
    ipos.sort(
        key=lambda x: (
            0 if x.total_subscription is not None else 1,
            -(x.total_subscription if x.total_subscription is not None else 0.0),
            _STATUS_SORT_ORDER.get(x.status, 9),
            -(x.open_date.toordinal() if x.open_date else 0),
        )
    )
    items = []
    for ipo in ipos:
        summary = serialize_ipo_summary(ipo, watchlisted)
        summary["subscription_history"] = [
            {
                "id": h.id,
                "day_label": h.day_label,
                "rii": h.rii,
                "nii": h.nii,
                "qib": h.qib,
                "employee": h.employee,
                "shareholder": h.shareholder,
                "total": h.total,
                "source": h.source,
                "recorded_at": h.recorded_at,
            }
            for h in ipo.subscription_history
        ]
        items.append(summary)

    return {
        "source_note": "Total subscription sourced from exchange public-issue feed via IPOAlerts.in (delayed). Category-wise RII/NII/QIB breakdowns appear when provided by an authorized exchange feed (NSE_API_KEY) or manual verified Admin entry.",
        "data_status": get_data_status_summary(db),
        "items": items,
    }


@router.get("/calendar")
def get_ipo_calendar(
    category: Optional[str] = Query(None, pattern="^(MAINBOARD|SME)$"),
    db: Session = Depends(get_db),
):
    q = db.query(IPO)
    if category:
        q = q.filter(IPO.category == category)
    ipos = q.all()

    events: List[dict] = []
    event_defs = [
        ("open_date", "OPEN", "IPO Opens"),
        ("close_date", "CLOSE", "IPO Closes"),
        ("allotment_date", "ALLOTMENT", "Allotment Date"),
        ("refund_date", "REFUND", "Refund Initiation"),
        ("listing_date", "LISTING", "Listing Date"),
    ]
    for ipo in ipos:
        for attr, etype, label in event_defs:
            dt = getattr(ipo, attr)
            if dt:
                if ipo.price_band_min is not None and ipo.price_band_max is not None:
                    price_band = f"₹{ipo.price_band_min:.0f}–₹{ipo.price_band_max:.0f}"
                else:
                    price_band = "TBA"
                events.append(
                    {
                        "id": f"{ipo.id}-{etype}",
                        "ipo_id": ipo.id,
                        "ipo_slug": ipo.slug,
                        "ipo_name": ipo.ipo_name,
                        "category": ipo.category,
                        "status": ipo.status,
                        "event_type": etype,
                        "label": label,
                        "date": dt.isoformat(),
                        "price_band": price_band,
                        "is_demo_data": ipo.is_demo_data,
                    }
                )
    events.sort(key=lambda e: e["date"])
    return {"events": events}
