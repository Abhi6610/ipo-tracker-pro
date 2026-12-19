import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.database.session import get_db
from app.models.entities import (
    AdminUser,
    AuditLog,
    DataSource,
    IPO,
    IPODocument,
    IPOFinancial,
    IPOGmpHistory,
    IPOSubscriptionHistory,
    SyncLog,
    User,
)
from app.providers.registry import provider_registry
from app.schemas.ipo import IPOCreateUpdate
from app.schemas.portfolio import (
    DocumentRecordCreate,
    FinancialRecordCreate,
    GmpRecordCreate,
    SubscriptionRecordCreate,
)
from app.services.alert_service import evaluate_alerts_for_ipo
from app.services.calculation_service import calc_min_investment
from app.services.serializers import serialize_ipo_summary
from app.services.sync_service import get_data_status_summary, sync_provider
from app.services.websocket_manager import ws_manager

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "ipo"


def _log_audit(
    db: Session,
    admin: AdminUser,
    user: User,
    action: str,
    entity_type: str,
    entity_id: str | None,
    details: dict,
    request: Request,
) -> None:
    db.add(
        AuditLog(
            admin_user_id=admin.id,
            actor_email=user.email,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=request.client.host if request.client else None,
        )
    )


@router.get("/overview")
def admin_overview(
    _admin: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return {
        "counts": {
            "ipos": db.query(IPO).count(),
            "users": db.query(User).count(),
            "data_sources": db.query(DataSource).count(),
            "audit_logs": db.query(AuditLog).count(),
            "sync_logs": db.query(SyncLog).count(),
        },
        "providers": provider_registry.get_provider_status(),
        "data_status": get_data_status_summary(db),
    }


@router.post("/ipos", status_code=status.HTTP_201_CREATED)
def admin_create_ipo(
    payload: IPOCreateUpdate,
    request: Request,
    admin: AdminUser = Depends(require_admin),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.price_band_min is not None and payload.price_band_max is not None and payload.price_band_max < payload.price_band_min:
        raise HTTPException(status_code=400, detail="price_band_max must be >= price_band_min")

    slug = payload.slug or _slugify(payload.ipo_name)
    if db.query(IPO).filter(IPO.slug == slug).first():
        slug = f"{slug}-{int(datetime.now(timezone.utc).timestamp())}"

    total_size = payload.total_issue_size_cr
    if total_size is None and payload.fresh_issue_cr is not None and payload.ofs_cr is not None:
        total_size = round(payload.fresh_issue_cr + payload.ofs_cr, 2)

    ipo = IPO(
        slug=slug,
        company_name=payload.company_name,
        ipo_name=payload.ipo_name,
        logo_initials=payload.logo_initials.upper(),
        logo_color=payload.logo_color,
        category=payload.category,
        status=payload.status,
        industry=payload.industry,
        description=payload.description,
        business_model=payload.business_model,
        website=payload.website,
        promoters=payload.promoters,
        registrar_name=payload.registrar_name,
        registrar_url=payload.registrar_url,
        lead_managers=payload.lead_managers,
        exchanges=payload.exchanges,
        symbol_nse=payload.symbol_nse,
        symbol_bse=payload.symbol_bse,
        issue_type=payload.issue_type,
        fresh_issue_cr=payload.fresh_issue_cr,
        ofs_cr=payload.ofs_cr,
        total_issue_size_cr=total_size,
        price_band_min=payload.price_band_min,
        price_band_max=payload.price_band_max,
        face_value=payload.face_value,
        lot_size=payload.lot_size,
        min_investment=calc_min_investment(payload.price_band_max, payload.lot_size),
        issue_price=payload.issue_price,
        listing_price=payload.listing_price,
        current_market_price=payload.current_market_price,
        has_employee_category=payload.has_employee_category,
        has_shareholder_category=payload.has_shareholder_category,
        employee_discount=payload.employee_discount,
        open_date=payload.open_date,
        close_date=payload.close_date,
        allotment_date=payload.allotment_date,
        refund_date=payload.refund_date,
        demat_credit_date=payload.demat_credit_date,
        listing_date=payload.listing_date,
        data_source=payload.data_source,
        is_demo_data=payload.is_demo_data,
        last_synced_at=datetime.now(timezone.utc),
    )
    db.add(ipo)
    db.flush()
    _log_audit(db, admin, current_user, "CREATE_IPO", "IPO", ipo.id, {"ipo_name": ipo.ipo_name}, request)
    db.commit()
    db.refresh(ipo)
    return serialize_ipo_summary(ipo)


@router.put("/ipos/{ipo_id}")
def admin_update_ipo(
    ipo_id: str,
    payload: IPOCreateUpdate,
    request: Request,
    admin: AdminUser = Depends(require_admin),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=404, detail="IPO not found")

    if payload.price_band_min is not None and payload.price_band_max is not None and payload.price_band_max < payload.price_band_min:
        raise HTTPException(status_code=400, detail="price_band_max must be >= price_band_min")

    for field in payload.model_dump(exclude={"slug", "total_issue_size_cr"}).keys():
        setattr(ipo, field, getattr(payload, field))
    ipo.total_issue_size_cr = (
        payload.total_issue_size_cr
        if payload.total_issue_size_cr is not None
        else (
            round(payload.fresh_issue_cr + payload.ofs_cr, 2)
            if payload.fresh_issue_cr is not None and payload.ofs_cr is not None
            else ipo.total_issue_size_cr
        )
    )
    ipo.min_investment = calc_min_investment(payload.price_band_max, payload.lot_size)
    ipo.last_synced_at = datetime.now(timezone.utc)

    _log_audit(db, admin, current_user, "UPDATE_IPO", "IPO", ipo.id, {"ipo_name": ipo.ipo_name, "status": ipo.status}, request)
    db.commit()
    db.refresh(ipo)
    return serialize_ipo_summary(ipo)


@router.post("/ipos/{ipo_id}/gmp")
async def admin_add_gmp(
    ipo_id: str,
    payload: GmpRecordCreate,
    request: Request,
    admin: AdminUser = Depends(require_admin),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=404, detail="IPO not found")

    now = datetime.now(timezone.utc)
    ipo.previous_gmp = ipo.current_gmp
    ipo.current_gmp = payload.gmp_value
    ipo.gmp_updated_at = now
    db.add(
        IPOGmpHistory(
            ipo_id=ipo.id,
            gmp_value=payload.gmp_value,
            kostak_rate=payload.kostak_rate,
            subject_to_sauda=payload.subject_to_sauda,
            source=payload.source,
            notes=payload.notes,
            recorded_at=now,
        )
    )
    _log_audit(db, admin, current_user, "UPDATE_GMP", "IPO", ipo.id, {"new_gmp": payload.gmp_value, "prev_gmp": ipo.previous_gmp}, request)
    db.commit()
    evaluate_alerts_for_ipo(db, ipo)
    db.refresh(ipo)
    summary = serialize_ipo_summary(ipo)
    await ws_manager.broadcast("gmp_updated", {"ipo_id": ipo.id, "ipo_name": ipo.ipo_name, "current_gmp": ipo.current_gmp, "gmp_change": summary["gmp_change"]})
    return summary


@router.post("/ipos/{ipo_id}/subscription")
async def admin_add_subscription(
    ipo_id: str,
    payload: SubscriptionRecordCreate,
    request: Request,
    admin: AdminUser = Depends(require_admin),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=404, detail="IPO not found")

    now = datetime.now(timezone.utc)
    ipo.rii_subscription = payload.rii
    ipo.nii_subscription = payload.nii
    ipo.qib_subscription = payload.qib
    ipo.employee_subscription = payload.employee
    ipo.shareholder_subscription = payload.shareholder
    ipo.total_subscription = payload.total
    ipo.subscription_updated_at = now

    db.add(
        IPOSubscriptionHistory(
            ipo_id=ipo.id,
            day_label=payload.day_label,
            rii=payload.rii,
            nii=payload.nii,
            qib=payload.qib,
            employee=payload.employee,
            shareholder=payload.shareholder,
            total=payload.total,
            source=payload.source,
            recorded_at=now,
        )
    )
    _log_audit(db, admin, current_user, "UPDATE_SUBSCRIPTION", "IPO", ipo.id, {"day": payload.day_label, "total": payload.total}, request)
    db.commit()
    evaluate_alerts_for_ipo(db, ipo)
    db.refresh(ipo)
    await ws_manager.broadcast("subscription_updated", {"ipo_id": ipo.id, "ipo_name": ipo.ipo_name, "total_subscription": ipo.total_subscription})
    return serialize_ipo_summary(ipo)


@router.post("/ipos/{ipo_id}/financials")
def admin_add_financial(
    ipo_id: str,
    payload: FinancialRecordCreate,
    request: Request,
    admin: AdminUser = Depends(require_admin),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=404, detail="IPO not found")

    existing = (
        db.query(IPOFinancial)
        .filter(IPOFinancial.ipo_id == ipo.id, IPOFinancial.fiscal_year == payload.fiscal_year)
        .first()
    )
    if existing:
        for k, v in payload.model_dump().items():
            setattr(existing, k, v)
        rec = existing
    else:
        rec = IPOFinancial(ipo_id=ipo.id, **payload.model_dump())
        db.add(rec)

    _log_audit(db, admin, current_user, "UPSERT_FINANCIALS", "IPO", ipo.id, {"fiscal_year": payload.fiscal_year}, request)
    db.commit()
    db.refresh(rec)
    return rec


@router.post("/ipos/{ipo_id}/documents")
def admin_add_document(
    ipo_id: str,
    payload: DocumentRecordCreate,
    request: Request,
    admin: AdminUser = Depends(require_admin),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ipo = db.query(IPO).filter(IPO.id == ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=404, detail="IPO not found")
    doc = IPODocument(ipo_id=ipo.id, **payload.model_dump())
    db.add(doc)
    _log_audit(db, admin, current_user, "ADD_DOCUMENT", "IPO", ipo.id, {"doc_type": payload.doc_type, "title": payload.title}, request)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/data-sources")
def admin_list_data_sources(
    _admin: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(DataSource).order_by(DataSource.name).all()


@router.post("/data-sources/{provider_key}/sync")
def admin_sync_data_source(
    provider_key: str,
    request: Request,
    force: bool = True,
    admin: AdminUser = Depends(require_admin),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    log = sync_provider(db, provider_key, force=force)
    _log_audit(db, admin, current_user, "TRIGGER_SYNC", "DATA_SOURCE", provider_key, {"status": log.status, "records": log.records_processed}, request)
    db.commit()
    return log


@router.post("/data-sources/{provider_key}/test")
def admin_test_data_source(
    provider_key: str,
    _admin: AdminUser = Depends(require_admin),
):
    res = provider_registry.test_provider(provider_key)
    if res is None:
        raise HTTPException(status_code=404, detail="Unknown provider")
    return {
        "provider_key": provider_key,
        "source": res.source,
        "is_configured": res.is_configured,
        "is_live": res.is_live,
        "is_preview": res.is_preview,
        "is_delayed": res.is_delayed,
        "message": res.message,
        "error": res.error,
        "fetched_at": res.fetched_at,
    }


@router.get("/sync-logs")
def admin_list_sync_logs(
    status_filter: str | None = None,
    _admin: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(SyncLog)
    if status_filter:
        q = q.filter(SyncLog.status == status_filter.upper())
    return q.order_by(desc(SyncLog.started_at)).limit(100).all()


@router.get("/audit-logs")
def admin_list_audit_logs(
    _admin: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(AuditLog).order_by(desc(AuditLog.created_at)).limit(100).all()
