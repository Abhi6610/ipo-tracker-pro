from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, get_optional_user
from app.database.session import get_db
from app.models.entities import IPO, IPOWatchlist, User
from app.schemas.ipo import IPODetailOut, IPOSummaryOut
from app.services.serializers import serialize_ipo_detail, serialize_ipo_summary

router = APIRouter(prefix="/ipos", tags=["IPOs"])


def _get_watchlisted_ids(db: Session, user: Optional[User]) -> set[str]:
    if not user:
        return set()
    rows = db.query(IPOWatchlist.ipo_id).filter(IPOWatchlist.user_id == user.id).all()
    return {r[0] for r in rows}


@router.get("", response_model=list[IPOSummaryOut])
def list_ipos(
    q: Optional[str] = Query(None, description="Search by company name, IPO name, industry, or category"),
    category: Optional[str] = Query(None, pattern="^(MAINBOARD|SME)$"),
    status_filter: Optional[str] = Query(None, alias="status", pattern="^(UPCOMING|ONGOING|CLOSED|LISTED)$"),
    min_gmp: Optional[float] = Query(None),
    max_gmp: Optional[float] = Query(None),
    min_sub: Optional[float] = Query(None),
    max_sub: Optional[float] = Query(None),
    open_from: Optional[str] = Query(None),
    open_to: Optional[str] = Query(None),
    sort_by: str = Query("open_date", pattern="^(open_date|close_date|listing_date|current_gmp|total_subscription|total_issue_size_cr|company_name)$"),
    sort_dir: str = Query("desc", pattern="^(asc|desc)$"),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    query = db.query(IPO)
    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                IPO.company_name.ilike(term),
                IPO.ipo_name.ilike(term),
                IPO.industry.ilike(term),
                IPO.category.ilike(term),
                IPO.status.ilike(term),
            )
        )
    if category:
        query = query.filter(IPO.category == category)
    if status_filter:
        query = query.filter(IPO.status == status_filter)
    if min_gmp is not None:
        query = query.filter(IPO.current_gmp >= min_gmp)
    if max_gmp is not None:
        query = query.filter(IPO.current_gmp <= max_gmp)
    if min_sub is not None:
        query = query.filter(IPO.total_subscription >= min_sub)
    if max_sub is not None:
        query = query.filter(IPO.total_subscription <= max_sub)
    if open_from:
        query = query.filter(IPO.open_date >= open_from)
    if open_to:
        query = query.filter(IPO.open_date <= open_to)

    col = getattr(IPO, sort_by)
    order_fn = asc if sort_dir == "asc" else desc
    ipos = query.order_by(order_fn(col)).offset(offset).limit(limit).all()
    watchlisted = _get_watchlisted_ids(db, current_user)
    return [serialize_ipo_summary(i, watchlisted) for i in ipos]


@router.get("/search", response_model=list[IPOSummaryOut])
def search_ipos(
    q: str = Query(..., min_length=1, max_length=100),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    term = f"%{q.strip()}%"
    ipos = (
        db.query(IPO)
        .filter(
            or_(
                IPO.company_name.ilike(term),
                IPO.ipo_name.ilike(term),
                IPO.industry.ilike(term),
                IPO.category.ilike(term),
                IPO.status.ilike(term),
                IPO.symbol_nse.ilike(term),
            )
        )
        .order_by(desc(IPO.open_date))
        .limit(20)
        .all()
    )
    watchlisted = _get_watchlisted_ids(db, current_user)
    return [serialize_ipo_summary(i, watchlisted) for i in ipos]


@router.get("/{id_or_slug}", response_model=IPODetailOut)
def get_ipo_detail(
    id_or_slug: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    ipo = (
        db.query(IPO)
        .options(
            joinedload(IPO.financials),
            joinedload(IPO.gmp_history),
            joinedload(IPO.subscription_history),
            joinedload(IPO.documents),
        )
        .filter(or_(IPO.id == id_or_slug, IPO.slug == id_or_slug))
        .first()
    )
    if not ipo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IPO not found")
    watchlisted = _get_watchlisted_ids(db, current_user)
    return serialize_ipo_detail(ipo, watchlisted)


@router.post("/{ipo_id}/watchlist")
def toggle_watchlist(
    ipo_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IPO not found")
    existing = (
        db.query(IPOWatchlist)
        .filter(IPOWatchlist.user_id == current_user.id, IPOWatchlist.ipo_id == ipo.id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"ipo_id": ipo.id, "is_watchlisted": False}
    db.add(IPOWatchlist(user_id=current_user.id, ipo_id=ipo.id))
    db.commit()
    return {"ipo_id": ipo.id, "is_watchlisted": True}
