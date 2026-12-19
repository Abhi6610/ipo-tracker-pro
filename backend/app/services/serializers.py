from typing import Optional, Set

from app.models.entities import (
    AllotmentRecord,
    ApplicantProfile,
    IPO,
    IPOApplication,
    IPODocument,
    IPOFinancial,
    IPOGmpHistory,
    IPOSubscriptionHistory,
    PortfolioTransaction,
    User,
    UserAlert,
)
from app.services.calculation_service import (
    calc_gmp_metrics,
    calc_listing_gain_pct,
    calc_transaction_pnl,
)


def serialize_user(user: User) -> dict:
    admin = user.admin_record
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "is_admin": bool(admin and admin.is_active),
        "admin_role": admin.role if (admin and admin.is_active) else None,
        "auth_provider": user.auth_provider,
        "timezone": user.timezone,
        "notification_preferences": user.notification_preferences or {},
        "created_at": user.created_at,
    }


def serialize_ipo_summary(ipo: IPO, watchlisted_ids: Optional[Set[str]] = None) -> dict:
    gmp = calc_gmp_metrics(ipo.price_band_max, ipo.current_gmp, ipo.previous_gmp, ipo.lot_size)
    listing_gain = calc_listing_gain_pct(ipo.issue_price or ipo.price_band_max, ipo.listing_price)
    return {
        "id": ipo.id,
        "slug": ipo.slug,
        "company_name": ipo.company_name,
        "ipo_name": ipo.ipo_name,
        "logo_initials": ipo.logo_initials,
        "logo_color": ipo.logo_color,
        "logo_url": ipo.logo_url,
        "category": ipo.category,
        "status": ipo.status,
        "industry": ipo.industry,
        "fresh_issue_cr": ipo.fresh_issue_cr,
        "ofs_cr": ipo.ofs_cr,
        "total_issue_size_cr": ipo.total_issue_size_cr,
        "price_band_min": ipo.price_band_min,
        "price_band_max": ipo.price_band_max,
        "lot_size": ipo.lot_size,
        "min_investment": ipo.min_investment,
        "issue_price": ipo.issue_price,
        "listing_price": ipo.listing_price,
        "current_market_price": ipo.current_market_price,
        "price_is_delayed": ipo.price_is_delayed,
        "price_updated_at": ipo.price_updated_at,
        "has_employee_category": ipo.has_employee_category,
        "has_shareholder_category": ipo.has_shareholder_category,
        "employee_discount": ipo.employee_discount,
        "open_date": ipo.open_date,
        "close_date": ipo.close_date,
        "allotment_date": ipo.allotment_date,
        "refund_date": ipo.refund_date,
        "listing_date": ipo.listing_date,
        "current_gmp": ipo.current_gmp,
        "previous_gmp": ipo.previous_gmp,
        "gmp_change": gmp["gmp_change"],
        "gmp_percent": gmp["gmp_percent"],
        "estimated_listing_price": gmp["estimated_listing_price"],
        "estimated_lot_profit": gmp["estimated_lot_profit"],
        "gmp_source": ipo.gmp_source,
        "gmp_updated_at": ipo.gmp_updated_at,
        "total_subscription": ipo.total_subscription,
        "rii_subscription": ipo.rii_subscription,
        "nii_subscription": ipo.nii_subscription,
        "qib_subscription": ipo.qib_subscription,
        "employee_subscription": ipo.employee_subscription,
        "shareholder_subscription": ipo.shareholder_subscription,
        "shares_offered": ipo.shares_offered,
        "shares_bid": ipo.shares_bid,
        "subscription_source": ipo.subscription_source,
        "subscription_updated_at": ipo.subscription_updated_at,
        "listing_gain_pct": listing_gain,
        "registrar_name": ipo.registrar_name,
        "registrar_url": ipo.registrar_url,
        "nse_info_url": ipo.nse_info_url,
        "bse_info_url": ipo.bse_info_url,
        "prospectus_url": ipo.prospectus_url,
        "exchanges": ipo.exchanges or [],
        "data_source": ipo.data_source,
        "is_demo_data": ipo.is_demo_data,
        "is_verified": ipo.is_verified,
        "is_delayed_data": ipo.is_delayed_data,
        "source_updated_at": ipo.source_updated_at,
        "last_synced_at": ipo.last_synced_at,
        "is_watchlisted": (ipo.id in watchlisted_ids) if watchlisted_ids else False,
    }


def serialize_ipo_detail(ipo: IPO, watchlisted_ids: Optional[Set[str]] = None) -> dict:
    data = serialize_ipo_summary(ipo, watchlisted_ids)
    data.update(
        {
            "description": ipo.description,
            "business_model": ipo.business_model,
            "website": ipo.website,
            "promoters": ipo.promoters or [],
            "lead_managers": ipo.lead_managers or [],
            "strengths": ipo.strengths or [],
            "risks": ipo.risks or [],
            "symbol_nse": ipo.symbol_nse,
            "symbol_bse": ipo.symbol_bse,
            "isin": ipo.isin,
            "issue_type": ipo.issue_type,
            "face_value": ipo.face_value,
            "demat_credit_date": ipo.demat_credit_date,
            "financials": ipo.financials,
            "gmp_history": ipo.gmp_history,
            "subscription_history": ipo.subscription_history,
            "documents": ipo.documents,
        }
    )
    return data


def serialize_application(app: IPOApplication) -> dict:
    ipo = app.ipo
    applicant = app.applicant_profile
    demat = app.demat_account
    allot = app.allotment_record
    return {
        "id": app.id,
        "ipo_id": app.ipo_id,
        "ipo_name": ipo.ipo_name,
        "ipo_slug": ipo.slug,
        "ipo_status": ipo.status,
        "ipo_category": ipo.category,
        "lot_size": ipo.lot_size,
        "listing_date": ipo.listing_date,
        "applicant_profile_id": app.applicant_profile_id,
        "applicant_name": applicant.full_name,
        "relationship_label": applicant.relationship_label,
        "pan_masked": applicant.pan_masked,
        "demat_account_id": app.demat_account_id,
        "broker_name": demat.broker_name,
        "demat_masked": demat.demat_masked,
        "application_date": app.application_date,
        "investor_category": app.investor_category,
        "lots": app.lots,
        "shares_applied": app.shares_applied,
        "bid_price": app.bid_price,
        "application_amount": app.application_amount,
        "upi_mandate_status": app.upi_mandate_status,
        "application_status": app.application_status,
        "exchange_ref_number": app.exchange_ref_number,
        "notes": app.notes,
        "allotment_status": allot.allotment_status if allot else None,
        "shares_allotted": allot.shares_allotted if allot else None,
        "created_at": app.created_at,
        "updated_at": app.updated_at,
    }


def serialize_allotment(rec: AllotmentRecord) -> dict:
    app = rec.application
    ipo = rec.ipo
    applicant = app.applicant_profile
    demat = app.demat_account
    return {
        "id": rec.id,
        "application_id": rec.application_id,
        "ipo_id": rec.ipo_id,
        "ipo_name": ipo.ipo_name,
        "ipo_slug": ipo.slug,
        "registrar_name": ipo.registrar_name,
        "registrar_url": ipo.registrar_url,
        "applicant_name": applicant.full_name,
        "pan_masked": applicant.pan_masked,
        "demat_masked": demat.demat_masked,
        "broker_name": demat.broker_name,
        "investor_category": app.investor_category,
        "application_amount": app.application_amount,
        "allotment_status": rec.allotment_status,
        "allotment_date": rec.allotment_date,
        "shares_applied": rec.shares_applied,
        "shares_allotted": rec.shares_allotted,
        "amount_utilized": rec.amount_utilized,
        "amount_refunded": rec.amount_refunded,
        "registrar_ref": rec.registrar_ref,
        "source": rec.source,
        "notes": rec.notes,
        "updated_at": rec.updated_at,
    }


def serialize_portfolio_tx(tx: PortfolioTransaction) -> dict:
    ipo = tx.ipo
    pnl = calc_transaction_pnl(
        allotted_shares=tx.allotted_shares,
        sold_shares=tx.sold_shares,
        issue_price=tx.issue_price,
        selling_price=tx.selling_price,
        listing_price=tx.listing_price if tx.listing_price is not None else ipo.listing_price,
        current_market_price=ipo.current_market_price,
        brokerage=tx.brokerage,
        taxes_and_charges=tx.taxes_and_charges,
    )
    return {
        "id": tx.id,
        "ipo_id": tx.ipo_id,
        "ipo_name": ipo.ipo_name,
        "ipo_slug": ipo.slug,
        "ipo_category": ipo.category,
        "applicant_profile_id": tx.applicant_profile_id,
        "applicant_name": tx.applicant_profile.full_name if tx.applicant_profile else None,
        "allotted_shares": tx.allotted_shares,
        "sold_shares": tx.sold_shares,
        "remaining_shares": pnl.remaining_shares,
        "issue_price": tx.issue_price,
        "listing_price": tx.listing_price if tx.listing_price is not None else ipo.listing_price,
        "current_market_price": ipo.current_market_price,
        "selling_price": tx.selling_price,
        "purchase_date": tx.purchase_date,
        "selling_date": tx.selling_date,
        "brokerage": tx.brokerage,
        "taxes_and_charges": tx.taxes_and_charges,
        "gross_investment": pnl.gross_investment,
        "cost_of_sold": pnl.cost_of_sold,
        "gross_sale_value": pnl.gross_sale_value,
        "gross_pnl": pnl.gross_pnl,
        "net_realized_pnl": pnl.net_realized_pnl,
        "unrealized_pnl": pnl.unrealized_pnl,
        "total_pnl": pnl.total_pnl,
        "return_pct": pnl.return_pct,
        "listing_gain_pct": pnl.listing_gain_pct,
        "notes": tx.notes,
        "created_at": tx.created_at,
    }


def serialize_alert(alert: UserAlert) -> dict:
    return {
        "id": alert.id,
        "ipo_id": alert.ipo_id,
        "ipo_name": alert.ipo.ipo_name,
        "ipo_slug": alert.ipo.slug,
        "alert_type": alert.alert_type,
        "threshold_value": alert.threshold_value,
        "is_active": alert.is_active,
        "is_triggered": alert.is_triggered,
        "triggered_at": alert.triggered_at,
        "notes": alert.notes,
        "created_at": alert.created_at,
    }
