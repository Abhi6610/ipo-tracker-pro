from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.entities import (
    ApplicantProfile,
    Broker,
    IPO,
    IPOApplication,
    IPOWatchlist,
    PortfolioTransaction,
    User,
)
from app.services.calculation_service import calc_listing_gain_pct, calc_transaction_pnl
from app.services.serializers import serialize_ipo_summary
from app.services.websocket_manager import ws_manager

router = APIRouter(tags=["Analytics & Misc"])


@router.get("/brokers")
def list_brokers(db: Session = Depends(get_db)):
    brokers = db.query(Broker).filter(Broker.is_active.is_(True)).order_by(Broker.name).all()
    return [
        {
            "id": b.id,
            "name": b.name,
            "code": b.code,
            "default_depository": b.default_depository,
            "website": b.website,
            "supports_asba": b.supports_asba,
            "supports_upi": b.supports_upi,
        }
        for b in brokers
    ]


@router.get("/watchlists")
def list_watchlists(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(IPOWatchlist)
        .filter(IPOWatchlist.user_id == current_user.id)
        .all()
    )
    watchlisted_ids = {r.ipo_id for r in rows}
    return [
        {
            "id": r.id,
            "ipo_id": r.ipo_id,
            "notes": r.notes,
            "created_at": r.created_at,
            "ipo": serialize_ipo_summary(r.ipo, watchlisted_ids),
        }
        for r in rows
    ]


@router.get("/analytics")
def get_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ipos = db.query(IPO).all()
    apps = db.query(IPOApplication).filter(IPOApplication.user_id == current_user.id).all()
    txs = db.query(PortfolioTransaction).filter(PortfolioTransaction.user_id == current_user.id).all()
    applicants = db.query(ApplicantProfile).filter(ApplicantProfile.user_id == current_user.id).all()

    # Category breakdown
    by_category = {
        "MAINBOARD": sum(1 for i in ipos if i.category == "MAINBOARD"),
        "SME": sum(1 for i in ipos if i.category == "SME"),
    }
    by_status = {
        st: sum(1 for i in ipos if i.status == st)
        for st in ("UPCOMING", "ONGOING", "CLOSED", "LISTED")
    }

    # Applicant hit-rate analysis
    applicant_stats = []
    for ap in applicants:
        ap_apps = [a for a in apps if a.applicant_profile_id == ap.id]
        decided = [a for a in ap_apps if a.application_status in ("ALLOTTED", "PARTIALLY_ALLOTTED", "NOT_ALLOTTED")]
        won = [a for a in decided if a.application_status in ("ALLOTTED", "PARTIALLY_ALLOTTED")]
        applicant_stats.append(
            {
                "applicant_id": ap.id,
                "applicant_name": ap.full_name,
                "relationship": ap.relationship_label,
                "total_applications": len(ap_apps),
                "decided_applications": len(decided),
                "allotted_count": len(won),
                "hit_rate_pct": round((len(won) / len(decided)) * 100, 1) if decided else 0.0,
                "total_applied_amount": round(sum(a.application_amount for a in ap_apps), 2),
            }
        )

    # Listed IPO performance comparison (only IPOs with real listing prices)
    listed_perf = []
    for i in [x for x in ipos if x.status == "LISTED" and x.listing_price is not None]:
        gain = calc_listing_gain_pct(i.issue_price or i.price_band_max, i.listing_price)
        listed_perf.append(
            {
                "ipo_name": i.ipo_name,
                "category": i.category,
                "issue_price": i.issue_price or i.price_band_max,
                "listing_price": i.listing_price,
                "current_market_price": i.current_market_price,
                "listing_gain_pct": gain,
                "total_subscription": i.total_subscription,
            }
        )

    # Monthly/IPO P&L breakdown
    pnl_by_ipo: dict[str, dict] = {}
    for tx in txs:
        res = calc_transaction_pnl(
            allotted_shares=tx.allotted_shares,
            sold_shares=tx.sold_shares,
            issue_price=tx.issue_price,
            selling_price=tx.selling_price,
            listing_price=tx.listing_price or tx.ipo.listing_price,
            current_market_price=tx.ipo.current_market_price,
            brokerage=tx.brokerage,
            taxes_and_charges=tx.taxes_and_charges,
        )
        entry = pnl_by_ipo.setdefault(
            tx.ipo.ipo_name,
            {"ipo_name": tx.ipo.ipo_name, "investment": 0.0, "realized_pnl": 0.0, "unrealized_pnl": 0.0, "total_pnl": 0.0},
        )
        entry["investment"] = round(entry["investment"] + res.gross_investment, 2)
        entry["realized_pnl"] = round(entry["realized_pnl"] + res.net_realized_pnl, 2)
        entry["unrealized_pnl"] = round(entry["unrealized_pnl"] + res.unrealized_pnl, 2)
        entry["total_pnl"] = round(entry["total_pnl"] + res.total_pnl, 2)

    return {
        "by_category": by_category,
        "by_status": by_status,
        "applicant_stats": applicant_stats,
        "listed_performance": listed_perf,
        "pnl_by_ipo": list(pnl_by_ipo.values()),
    }


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        await websocket.send_json({"event": "connected", "data": {"message": "IPO Tracker Pro live stream connected"}})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"event": "pong", "data": {}})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
