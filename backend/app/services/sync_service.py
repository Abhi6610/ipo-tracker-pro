"""Centralized Live Market Data Synchronization Service.

Implements:
- Strict validation before persisting (dates, price bands, subscription, GMP, duplicates)
- TTL cache to avoid unnecessary API calls on page refreshes
- Append-only history for IPOGmpHistory & IPOSubscriptionHistory (never overwrites!)
- Source tracking, timestamps, error logging, and SyncLog persistence
"""
import logging
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    DataSource,
    IPO,
    IPODocument,
    IPOGmpHistory,
    IPOSubscriptionHistory,
    SyncLog,
)
from app.providers.registry import provider_registry
from app.services.alert_service import evaluate_alerts_for_ipo
from app.services.websocket_manager import ws_manager

logger = logging.getLogger(__name__)

# Simple in-memory TTL cache for sync throttling
_last_sync_epoch: Dict[str, float] = {}


def validate_normalized_ipo(rec: dict) -> Tuple[bool, Optional[str]]:
    name = (rec.get("company_name") or "").strip()
    if len(name) < 2:
        return False, "Invalid or empty company name"
    p_min = rec.get("price_band_min")
    p_max = rec.get("price_band_max")
    if p_min is not None and p_min < 0:
        return False, f"Negative price_band_min for {name}"
    if p_max is not None and p_max < 0:
        return False, f"Negative price_band_max for {name}"
    if p_min is not None and p_max is not None and p_max < p_min:
        return False, f"price_band_max ({p_max}) < price_band_min ({p_min}) for {name}"
    open_d = rec.get("open_date")
    close_d = rec.get("close_date")
    if open_d and close_d and close_d < open_d:
        return False, f"close_date ({close_d}) before open_date ({open_d}) for {name}"
    sub = rec.get("total_subscription")
    if sub is not None and sub < 0:
        return False, f"Negative subscription ({sub}) for {name}"
    if rec.get("category") not in ("MAINBOARD", "SME"):
        return False, f"Invalid category for {name}"
    if rec.get("status") not in ("UPCOMING", "ONGOING", "CLOSED", "LISTED"):
        return False, f"Invalid status for {name}"
    return True, None


def _upsert_real_ipo(db: Session, rec: dict, now: datetime) -> Tuple[Optional[IPO], str]:
    valid, reason = validate_normalized_ipo(rec)
    if not valid:
        logger.warning("Rejected invalid IPO record: %s", reason)
        return None, "rejected"

    ext_id = rec.get("external_id")
    slug = rec["slug"]
    sym_nse = rec.get("symbol_nse")
    existing = None
    filters = [IPO.slug == slug]
    if ext_id:
        filters.append(IPO.external_id == ext_id)
    if sym_nse:
        filters.append(IPO.symbol_nse == sym_nse)
    existing = db.query(IPO).filter(or_(*filters)).first()

    raw_docs = rec.get("raw_documents") or []
    is_new = existing is None
    if is_new:
        ipo = IPO(
            slug=slug,
            external_id=ext_id,
            company_name=rec["company_name"],
            ipo_name=rec["ipo_name"],
            logo_initials=rec["logo_initials"],
            logo_color=rec["logo_color"],
            logo_url=rec.get("logo_url"),
            category=rec["category"],
            status=rec["status"],
            industry=rec["industry"],
            description=rec["description"],
            business_model=rec.get("business_model"),
            website=rec.get("website"),
            exchanges=rec.get("exchanges") or [],
            symbol_nse=rec.get("symbol_nse"),
            symbol_bse=rec.get("symbol_bse"),
            nse_info_url=rec.get("nse_info_url"),
            bse_info_url=rec.get("bse_info_url"),
            prospectus_url=rec.get("prospectus_url"),
            issue_type=rec.get("issue_type") or "IPO",
            total_issue_size_cr=rec.get("total_issue_size_cr"),
            price_band_min=rec.get("price_band_min"),
            price_band_max=rec.get("price_band_max"),
            lot_size=rec.get("lot_size"),
            min_investment=rec.get("min_investment"),
            open_date=rec.get("open_date"),
            close_date=rec.get("close_date"),
            allotment_date=rec.get("allotment_date"),
            refund_date=rec.get("refund_date"),
            demat_credit_date=rec.get("demat_credit_date"),
            listing_date=rec.get("listing_date"),
            total_subscription=rec.get("total_subscription"),
            shares_offered=rec.get("shares_offered"),
            shares_bid=rec.get("shares_bid"),
            subscription_source=rec.get("subscription_source"),
            subscription_updated_at=rec.get("subscription_updated_at"),
            current_gmp=rec.get("current_gmp"),
            previous_gmp=None,
            gmp_source=rec.get("gmp_source"),
            gmp_updated_at=now if rec.get("current_gmp") is not None else None,
            strengths=rec.get("strengths") or [],
            risks=rec.get("risks") or [],
            data_source=rec["data_source"],
            is_demo_data=False,
            is_verified=bool(rec.get("is_verified")),
            is_delayed_data=bool(rec.get("is_delayed_data", True)),
            source_updated_at=rec.get("source_updated_at") or now,
            last_synced_at=now,
        )
        db.add(ipo)
        db.flush()
    else:
        ipo = existing
        # Update only non-null incoming fields so admin manual corrections are never wiped by partial feeds
        ipo.external_id = ext_id or ipo.external_id
        ipo.status = rec["status"]
        ipo.category = rec["category"]
        ipo.company_name = rec["company_name"]
        ipo.ipo_name = rec["ipo_name"]
        if rec.get("logo_url"):
            ipo.logo_url = rec["logo_url"]
        if rec.get("description"):
            ipo.description = rec["description"]
        if rec.get("website"):
            ipo.website = rec["website"]
        if rec.get("exchanges"):
            ipo.exchanges = rec["exchanges"]
        for fld in (
            "symbol_nse",
            "symbol_bse",
            "nse_info_url",
            "bse_info_url",
            "prospectus_url",
            "total_issue_size_cr",
            "price_band_min",
            "price_band_max",
            "lot_size",
            "min_investment",
            "open_date",
            "close_date",
            "allotment_date",
            "refund_date",
            "demat_credit_date",
            "listing_date",
            "shares_offered",
            "shares_bid",
        ):
            val = rec.get(fld)
            if val is not None:
                setattr(ipo, fld, val)
        if rec.get("strengths"):
            ipo.strengths = rec["strengths"]
        if rec.get("risks"):
            ipo.risks = rec["risks"]
        ipo.data_source = rec["data_source"]
        ipo.is_demo_data = False
        ipo.is_delayed_data = bool(rec.get("is_delayed_data", True))
        ipo.source_updated_at = rec.get("source_updated_at") or ipo.source_updated_at
        ipo.last_synced_at = now

    # Append-only Subscription history (never overwrite existing history!)
    incoming_sub = rec.get("total_subscription")
    sub_ts = rec.get("subscription_updated_at") or now
    if incoming_sub is not None:
        prev_sub_val = ipo.total_subscription
        ipo.total_subscription = incoming_sub
        ipo.subscription_source = rec.get("subscription_source") or rec["data_source"]
        ipo.subscription_updated_at = sub_ts

        # Append new history row only when timestamp or value genuinely changed
        last_hist = (
            db.query(IPOSubscriptionHistory)
            .filter(IPOSubscriptionHistory.ipo_id == ipo.id)
            .order_by(IPOSubscriptionHistory.recorded_at.desc())
            .first()
        )
        should_append = (
            last_hist is None
            or last_hist.total != incoming_sub
            or (sub_ts and last_hist.recorded_at and abs((sub_ts.replace(tzinfo=None) - last_hist.recorded_at.replace(tzinfo=None)).total_seconds()) > 60)
        )
        if should_append:
            day_label = sub_ts.strftime("%d %b")
            db.add(
                IPOSubscriptionHistory(
                    ipo_id=ipo.id,
                    day_label=day_label,
                    rii=None,
                    nii=None,
                    qib=None,
                    total=incoming_sub,
                    source=rec.get("subscription_source") or rec["data_source"],
                    recorded_at=sub_ts,
                )
            )
            db.flush()
        if prev_sub_val != incoming_sub:
            evaluate_alerts_for_ipo(db, ipo)

    # Append-only GMP history (only when a real GMP value was returned!)
    incoming_gmp = rec.get("current_gmp")
    if incoming_gmp is not None:
        if ipo.current_gmp is not None and ipo.current_gmp != incoming_gmp:
            ipo.previous_gmp = ipo.current_gmp
        ipo.current_gmp = incoming_gmp
        ipo.gmp_source = rec.get("gmp_source") or "IPOAlerts.in GMP (Unofficial)"
        ipo.gmp_updated_at = now
        last_g = (
            db.query(IPOGmpHistory)
            .filter(IPOGmpHistory.ipo_id == ipo.id)
            .order_by(IPOGmpHistory.recorded_at.desc())
            .first()
        )
        if last_g is None or last_g.gmp_value != incoming_gmp:
            db.add(
                IPOGmpHistory(
                    ipo_id=ipo.id,
                    gmp_value=incoming_gmp,
                    source=ipo.gmp_source,
                    notes="Fetched from authorized GMP feed (unofficial & speculative).",
                    recorded_at=now,
                )
            )
            db.flush()
            evaluate_alerts_for_ipo(db, ipo)

    # Official prospectus/document links (deduplicated by URL)
    for d in raw_docs:
        exists_doc = (
            db.query(IPODocument)
            .filter(IPODocument.ipo_id == ipo.id, IPODocument.url == d["url"])
            .first()
        )
        if not exists_doc:
            db.add(IPODocument(ipo_id=ipo.id, doc_type=d["doc_type"], title=d["title"], url=d["url"]))

    return ipo, "created" if is_new else "updated"


def sync_provider(
    db: Session,
    provider_key: str,
    force: bool = False,
    min_cooldown_seconds: Optional[float] = None,
) -> SyncLog:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    now_epoch = time.monotonic()

    ds = db.query(DataSource).filter(DataSource.provider_key == provider_key).first()
    last_t = _last_sync_epoch.get(provider_key, 0.0)
    ttl = float(settings.SYNC_CACHE_TTL_SECONDS) if min_cooldown_seconds is None else max(0.0, float(min_cooldown_seconds))
    if not force and last_t > 0 and (now_epoch - last_t) < ttl:
        retry_after = int(max(1, ttl - (now_epoch - last_t)))
        log = SyncLog(
            data_source_id=ds.id if ds else None,
            provider_key=provider_key,
            status="SKIPPED",
            records_processed=0,
            message=f"Data is already fresh (next upstream sync allowed in {retry_after}s).",
            started_at=now,
            completed_at=now,
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    if provider_key == "ipoalerts":
        result = provider_registry.ipoalerts.fetch_ipos()
        if not result.is_live or not result.data:
            if ds:
                ds.status = "DEGRADED"
                ds.last_sync_at = now
                ds.last_error = result.error or result.message
            log = SyncLog(
                data_source_id=ds.id if ds else None,
                provider_key=provider_key,
                status="FAILED",
                records_processed=0,
                message=result.error or result.message,
                started_at=now,
                completed_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(log)
            return log

        created = 0
        updated = 0
        rejected = 0
        for rec in result.data:
            _ipo, outcome = _upsert_real_ipo(db, rec, now)
            if outcome == "created":
                created += 1
            elif outcome == "updated":
                updated += 1
            else:
                rejected += 1

        _last_sync_epoch[provider_key] = now_epoch
        if ds:
            ds.status = "ACTIVE"
            ds.mode = "LIVE_PREVIEW" if result.is_preview else "AUTHORIZED_API"
            ds.last_sync_at = now
            ds.last_success_at = now
            ds.last_error = result.error

        msg = f"{result.message} (created={created}, updated={updated}, rejected={rejected})"
        log = SyncLog(
            data_source_id=ds.id if ds else None,
            provider_key=provider_key,
            status="SUCCESS",
            records_processed=created + updated,
            message=msg,
            started_at=now,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        ws_manager.broadcast_sync("data_synced", {"provider": provider_key, "created": created, "updated": updated})
        return log

    # All other providers: check connectivity honestly without fabricating data
    test_res = provider_registry.test_provider(provider_key)
    if test_res is None:
        status_str = "SKIPPED"
        message = f"Unknown provider '{provider_key}'."
    elif not test_res.is_configured:
        status_str = "SKIPPED"
        message = test_res.message
    elif test_res.is_live:
        status_str = "SUCCESS"
        message = test_res.message
        if ds:
            ds.status = "ACTIVE"
            ds.last_success_at = now
            ds.last_error = None
    else:
        status_str = "FAILED"
        message = test_res.error or test_res.message
        if ds:
            ds.status = "DEGRADED"
            ds.last_error = message

    if ds:
        ds.last_sync_at = now
    log = SyncLog(
        data_source_id=ds.id if ds else None,
        provider_key=provider_key,
        status=status_str,
        records_processed=0,
        message=message,
        started_at=now,
        completed_at=datetime.now(timezone.utc),
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_data_status_summary(db: Session) -> dict:
    settings = get_settings()
    ipoalerts_ds = db.query(DataSource).filter(DataSource.provider_key == "ipoalerts").first()
    total_ipos = db.query(IPO).count()
    demo_ipos = db.query(IPO).filter(IPO.is_demo_data.is_(True)).count()
    has_full_key = bool(settings.IPOALERTS_API_KEY.strip())
    return {
        "mode": settings.DATA_PROVIDER_MODE,
        "has_full_ipo_api_key": has_full_key,
        "is_preview_feed": not has_full_key,
        "gmp_feed_configured": bool(settings.IPOALERTS_API_KEY.strip() and settings.IPOALERTS_ENABLE_GMP),
        "listing_price_api_configured": bool(settings.AUTHORIZED_MARKET_DATA_API_URL.strip() and settings.AUTHORIZED_MARKET_DATA_API_KEY.strip()),
        "financials_api_configured": bool(settings.AUTHORIZED_FINANCIALS_API_URL.strip() and settings.AUTHORIZED_FINANCIALS_API_KEY.strip()),
        "total_ipos": total_ipos,
        "demo_ipos_remaining": demo_ipos,
        "last_success_at": ipoalerts_ds.last_success_at if ipoalerts_ds else None,
        "last_error": ipoalerts_ds.last_error if ipoalerts_ds else None,
        "sync_interval_minutes": settings.SYNC_INTERVAL_MINUTES,
        "notice": (
            "Connected to real IPOAlerts.in preview feed (1 live Indian IPO per status). Add IPOALERTS_API_KEY in .env for complete listings."
            if not has_full_key
            else "Connected to authorized live market data feed."
        ),
    }
