from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.entities import (
    ApplicantProfile,
    IPO,
    IPOApplication,
    Notification,
    PortfolioTransaction,
    User,
    UserAlert,
)
from app.schemas.portfolio import (
    NotificationOut,
    PortfolioTransactionCreate,
    PortfolioTransactionOut,
    PortfolioTransactionUpdate,
    UserAlertCreate,
    UserAlertOut,
)
from app.services.serializers import serialize_alert, serialize_portfolio_tx

router = APIRouter(tags=["Portfolio, Notifications & Alerts"])


# ==============================================================================
# PORTFOLIO
# ==============================================================================
@router.get("/portfolio")
def get_portfolio(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    txs = (
        db.query(PortfolioTransaction)
        .options(
            joinedload(PortfolioTransaction.ipo),
            joinedload(PortfolioTransaction.applicant_profile),
        )
        .filter(PortfolioTransaction.user_id == current_user.id)
        .order_by(desc(PortfolioTransaction.purchase_date))
        .all()
    )
    items = [serialize_portfolio_tx(tx) for tx in txs]

    total_apps = db.query(IPOApplication).filter(IPOApplication.user_id == current_user.id).count()
    total_investment = round(sum(i["gross_investment"] for i in items), 2)
    total_allotted = sum(i["allotted_shares"] for i in items)
    total_sold = sum(i["sold_shares"] for i in items)
    current_holdings = sum(i["remaining_shares"] for i in items)
    realized_pnl = round(sum(i["net_realized_pnl"] for i in items), 2)
    unrealized_pnl = round(sum(i["unrealized_pnl"] for i in items), 2)
    total_pnl = round(realized_pnl + unrealized_pnl, 2)
    return_pct = round((total_pnl / total_investment) * 100, 2) if total_investment > 0 else 0.0

    return {
        "summary": {
            "total_applications": total_apps,
            "total_investment": total_investment,
            "total_shares_allotted": total_allotted,
            "total_shares_sold": total_sold,
            "current_holdings_shares": current_holdings,
            "realized_pnl": realized_pnl,
            "unrealized_pnl": unrealized_pnl,
            "total_pnl": total_pnl,
            "overall_return_pct": return_pct,
        },
        "items": items,
    }


@router.post("/portfolio/transactions", response_model=PortfolioTransactionOut, status_code=status.HTTP_201_CREATED)
def create_portfolio_transaction(
    payload: PortfolioTransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ipo = db.query(IPO).filter(IPO.id == payload.ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IPO not found")

    if payload.sold_shares > payload.allotted_shares:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="sold_shares cannot exceed allotted_shares",
        )
    if payload.applicant_profile_id:
        ap = (
            db.query(ApplicantProfile)
            .filter(ApplicantProfile.id == payload.applicant_profile_id, ApplicantProfile.user_id == current_user.id)
            .first()
        )
        if not ap:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant profile not found")

    tx = PortfolioTransaction(
        user_id=current_user.id,
        ipo_id=ipo.id,
        applicant_profile_id=payload.applicant_profile_id,
        application_id=payload.application_id,
        allotted_shares=payload.allotted_shares,
        sold_shares=payload.sold_shares,
        issue_price=payload.issue_price,
        listing_price=payload.listing_price,
        selling_price=payload.selling_price,
        purchase_date=payload.purchase_date,
        selling_date=payload.selling_date,
        brokerage=payload.brokerage,
        taxes_and_charges=payload.taxes_and_charges,
        notes=payload.notes,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    loaded = (
        db.query(PortfolioTransaction)
        .options(joinedload(PortfolioTransaction.ipo), joinedload(PortfolioTransaction.applicant_profile))
        .filter(PortfolioTransaction.id == tx.id)
        .first()
    )
    return serialize_portfolio_tx(loaded)


@router.put("/portfolio/transactions/{tx_id}", response_model=PortfolioTransactionOut)
def update_portfolio_transaction(
    tx_id: str,
    payload: PortfolioTransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tx = (
        db.query(PortfolioTransaction)
        .options(joinedload(PortfolioTransaction.ipo), joinedload(PortfolioTransaction.applicant_profile))
        .filter(PortfolioTransaction.id == tx_id, PortfolioTransaction.user_id == current_user.id)
        .first()
    )
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    if payload.sold_shares is not None:
        if payload.sold_shares > tx.allotted_shares:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="sold_shares cannot exceed allotted_shares")
        tx.sold_shares = payload.sold_shares
    if payload.listing_price is not None:
        tx.listing_price = payload.listing_price
    if payload.selling_price is not None:
        tx.selling_price = payload.selling_price
    if payload.selling_date is not None:
        tx.selling_date = payload.selling_date
    if payload.brokerage is not None:
        tx.brokerage = payload.brokerage
    if payload.taxes_and_charges is not None:
        tx.taxes_and_charges = payload.taxes_and_charges
    if payload.notes is not None:
        tx.notes = payload.notes

    db.commit()
    db.refresh(tx)
    return serialize_portfolio_tx(tx)


@router.delete("/portfolio/transactions/{tx_id}")
def delete_portfolio_transaction(
    tx_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tx = (
        db.query(PortfolioTransaction)
        .filter(PortfolioTransaction.id == tx_id, PortfolioTransaction.user_id == current_user.id)
        .first()
    )
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    db.delete(tx)
    db.commit()
    return {"id": tx_id, "deleted": True}


# ==============================================================================
# NOTIFICATIONS
# ==============================================================================
@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        q = q.filter(Notification.is_read.is_(False))
    return q.order_by(desc(Notification.created_at)).limit(100).all()


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read.is_(False)).update(
        {"is_read": True}
    )
    db.commit()
    return {"message": "All notifications marked as read"}


# ==============================================================================
# USER ALERTS
# ==============================================================================
@router.get("/alerts", response_model=list[UserAlertOut])
def list_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(UserAlert)
        .options(joinedload(UserAlert.ipo))
        .filter(UserAlert.user_id == current_user.id)
        .order_by(desc(UserAlert.created_at))
        .all()
    )
    return [serialize_alert(a) for a in rows]


@router.post("/alerts", response_model=UserAlertOut, status_code=status.HTTP_201_CREATED)
def create_alert(
    payload: UserAlertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ipo = db.query(IPO).filter(IPO.id == payload.ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IPO not found")
    alert = UserAlert(
        user_id=current_user.id,
        ipo_id=ipo.id,
        alert_type=payload.alert_type,
        threshold_value=payload.threshold_value,
        is_active=True,
        notes=payload.notes,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    loaded = db.query(UserAlert).options(joinedload(UserAlert.ipo)).filter(UserAlert.id == alert.id).first()
    return serialize_alert(loaded)


@router.delete("/alerts/{alert_id}")
def delete_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    alert = db.query(UserAlert).filter(UserAlert.id == alert_id, UserAlert.user_id == current_user.id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    db.delete(alert)
    db.commit()
    return {"id": alert_id, "deleted": True}
