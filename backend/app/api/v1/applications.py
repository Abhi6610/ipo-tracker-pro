from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.entities import (
    AllotmentRecord,
    ApplicantProfile,
    DematAccount,
    IPO,
    IPOApplication,
    User,
)
from app.schemas.application import (
    AllotmentOut,
    AllotmentUpdate,
    ApplicationCreate,
    ApplicationOut,
    ApplicationUpdate,
)
from app.services.calculation_service import calc_application_amount
from app.services.serializers import serialize_allotment, serialize_application

router = APIRouter(tags=["Applications & Allotments"])


@router.get("/applications")
def list_applications(
    ipo_id: Optional[str] = Query(None),
    applicant_id: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        db.query(IPOApplication)
        .options(
            joinedload(IPOApplication.ipo),
            joinedload(IPOApplication.applicant_profile),
            joinedload(IPOApplication.demat_account),
            joinedload(IPOApplication.allotment_record),
        )
        .filter(IPOApplication.user_id == current_user.id)
    )
    if ipo_id:
        q = q.filter(IPOApplication.ipo_id == ipo_id)
    if applicant_id:
        q = q.filter(IPOApplication.applicant_profile_id == applicant_id)
    if status_filter:
        q = q.filter(IPOApplication.application_status == status_filter)
    if category:
        q = q.filter(IPOApplication.investor_category == category)

    apps = q.order_by(desc(IPOApplication.application_date), desc(IPOApplication.created_at)).all()
    total_amount = round(sum(a.application_amount for a in apps), 2)
    blocked_statuses = {"SUBMITTED", "PENDING", "MANDATE_APPROVED", "MANDATE_PENDING"}
    blocked_amount = round(sum(a.application_amount for a in apps if a.application_status in blocked_statuses), 2)
    return {
        "summary": {
            "total_count": len(apps),
            "total_amount": total_amount,
            "blocked_amount": blocked_amount,
            "allotted_count": sum(1 for a in apps if a.application_status in ("ALLOTTED", "PARTIALLY_ALLOTTED")),
        },
        "items": [serialize_application(a) for a in apps],
    }


@router.post("/applications", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ipo = db.query(IPO).filter(IPO.id == payload.ipo_id).first()
    if not ipo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IPO not found")

    applicant = (
        db.query(ApplicantProfile)
        .filter(ApplicantProfile.id == payload.applicant_profile_id, ApplicantProfile.user_id == current_user.id)
        .first()
    )
    if not applicant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant profile not found")

    demat = (
        db.query(DematAccount)
        .filter(
            DematAccount.id == payload.demat_account_id,
            DematAccount.user_id == current_user.id,
            DematAccount.applicant_profile_id == applicant.id,
        )
        .first()
    )
    if not demat:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Demat account not found or does not belong to the selected applicant",
        )

    # Duplicate application prevention
    existing_for_ipo = (
        db.query(IPOApplication)
        .filter(
            IPOApplication.user_id == current_user.id,
            IPOApplication.ipo_id == ipo.id,
            IPOApplication.applicant_profile_id == applicant.id,
            IPOApplication.application_status != "REJECTED",
        )
        .all()
    )
    if existing_for_ipo:
        same_cat = any(a.investor_category == payload.investor_category for a in existing_for_ipo)
        if same_cat:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate application prevented: {applicant.full_name} already has an application for {ipo.ipo_name} in {payload.investor_category} category.",
            )
        if not payload.allow_multiple_categories:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{applicant.full_name} already applied for {ipo.ipo_name}. Enable 'allow_multiple_categories' only for a separate valid category (e.g. Employee/Shareholder).",
            )

    if not ipo.lot_size or ipo.lot_size <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lot size is not yet published for this IPO. Update it via Admin before recording an application.",
        )
    shares, amount = calc_application_amount(payload.lots, ipo.lot_size, payload.bid_price)
    app_obj = IPOApplication(
        user_id=current_user.id,
        ipo_id=ipo.id,
        applicant_profile_id=applicant.id,
        demat_account_id=demat.id,
        application_date=payload.application_date,
        investor_category=payload.investor_category,
        lots=payload.lots,
        shares_applied=shares,
        bid_price=payload.bid_price,
        application_amount=amount,
        upi_mandate_status=payload.upi_mandate_status.upper(),
        application_status=payload.application_status,
        exchange_ref_number=payload.exchange_ref_number,
        notes=payload.notes,
    )
    db.add(app_obj)
    db.flush()

    # Ensure every application has a corresponding AllotmentRecord entry for tracking
    allot_status = (
        payload.application_status
        if payload.application_status in ("ALLOTTED", "PARTIALLY_ALLOTTED", "NOT_ALLOTTED")
        else "PENDING"
    )
    allot_shares = shares if allot_status == "ALLOTTED" else 0
    utilized = round(allot_shares * (ipo.issue_price or payload.bid_price), 2)
    refunded = round(max(0.0, amount - utilized), 2) if allot_status != "PENDING" else 0.0
    db.add(
        AllotmentRecord(
            user_id=current_user.id,
            application_id=app_obj.id,
            ipo_id=ipo.id,
            allotment_status=allot_status,
            allotment_date=ipo.allotment_date,
            shares_applied=shares,
            shares_allotted=allot_shares,
            amount_utilized=utilized,
            amount_refunded=refunded,
            source="MANUAL_ENTRY",
        )
    )

    db.commit()
    db.refresh(app_obj)
    loaded = (
        db.query(IPOApplication)
        .options(
            joinedload(IPOApplication.ipo),
            joinedload(IPOApplication.applicant_profile),
            joinedload(IPOApplication.demat_account),
            joinedload(IPOApplication.allotment_record),
        )
        .filter(IPOApplication.id == app_obj.id)
        .first()
    )
    return serialize_application(loaded)


@router.put("/applications/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: str,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    app_obj = (
        db.query(IPOApplication)
        .options(
            joinedload(IPOApplication.ipo),
            joinedload(IPOApplication.applicant_profile),
            joinedload(IPOApplication.demat_account),
            joinedload(IPOApplication.allotment_record),
        )
        .filter(IPOApplication.id == application_id, IPOApplication.user_id == current_user.id)
        .first()
    )
    if not app_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    if payload.application_date is not None:
        app_obj.application_date = payload.application_date
    if payload.investor_category is not None:
        app_obj.investor_category = payload.investor_category
    if payload.lots is not None:
        app_obj.lots = payload.lots
    if payload.bid_price is not None:
        app_obj.bid_price = payload.bid_price
    if payload.upi_mandate_status is not None:
        app_obj.upi_mandate_status = payload.upi_mandate_status.upper()
    if payload.application_status is not None:
        app_obj.application_status = payload.application_status
    if payload.exchange_ref_number is not None:
        app_obj.exchange_ref_number = payload.exchange_ref_number
    if payload.notes is not None:
        app_obj.notes = payload.notes

    shares, amount = calc_application_amount(app_obj.lots, app_obj.ipo.lot_size, app_obj.bid_price)
    app_obj.shares_applied = shares
    app_obj.application_amount = amount

    # Keep linked allotment record in sync when status changes
    if app_obj.allotment_record:
        app_obj.allotment_record.shares_applied = shares
        if payload.application_status in ("ALLOTTED", "NOT_ALLOTTED"):
            app_obj.allotment_record.allotment_status = payload.application_status
            if payload.application_status == "ALLOTTED":
                app_obj.allotment_record.shares_allotted = shares
                utilized = round(shares * (app_obj.ipo.issue_price or app_obj.bid_price), 2)
                app_obj.allotment_record.amount_utilized = utilized
                app_obj.allotment_record.amount_refunded = round(max(0.0, amount - utilized), 2)
            else:
                app_obj.allotment_record.shares_allotted = 0
                app_obj.allotment_record.amount_utilized = 0.0
                app_obj.allotment_record.amount_refunded = amount

    db.commit()
    db.refresh(app_obj)
    return serialize_application(app_obj)


@router.delete("/applications/{application_id}")
def delete_application(
    application_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    app_obj = (
        db.query(IPOApplication)
        .filter(IPOApplication.id == application_id, IPOApplication.user_id == current_user.id)
        .first()
    )
    if not app_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    db.delete(app_obj)
    db.commit()
    return {"id": application_id, "deleted": True}


@router.get("/allotments")
def list_allotments(
    ipo_id: Optional[str] = Query(None),
    allotment_status: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        db.query(AllotmentRecord)
        .options(
            joinedload(AllotmentRecord.ipo),
            joinedload(AllotmentRecord.application).joinedload(IPOApplication.applicant_profile),
            joinedload(AllotmentRecord.application).joinedload(IPOApplication.demat_account),
        )
        .filter(AllotmentRecord.user_id == current_user.id)
    )
    if ipo_id:
        q = q.filter(AllotmentRecord.ipo_id == ipo_id)
    if allotment_status:
        q = q.filter(AllotmentRecord.allotment_status == allotment_status)

    rows = q.order_by(desc(AllotmentRecord.updated_at)).all()
    return {
        "disclaimer": "Allotment records reflect manual verified entries from official registrar portals. Automatic checking requires an authorized registrar integration.",
        "summary": {
            "total": len(rows),
            "allotted": sum(1 for r in rows if r.allotment_status in ("ALLOTTED", "PARTIALLY_ALLOTTED")),
            "not_allotted": sum(1 for r in rows if r.allotment_status == "NOT_ALLOTTED"),
            "pending": sum(1 for r in rows if r.allotment_status == "PENDING"),
            "total_utilized": round(sum(r.amount_utilized for r in rows), 2),
            "total_refunded": round(sum(r.amount_refunded for r in rows), 2),
        },
        "items": [serialize_allotment(r) for r in rows],
    }


@router.put("/allotments/{allotment_id}", response_model=AllotmentOut)
def update_allotment(
    allotment_id: str,
    payload: AllotmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = (
        db.query(AllotmentRecord)
        .options(
            joinedload(AllotmentRecord.ipo),
            joinedload(AllotmentRecord.application).joinedload(IPOApplication.applicant_profile),
            joinedload(AllotmentRecord.application).joinedload(IPOApplication.demat_account),
        )
        .filter(AllotmentRecord.id == allotment_id, AllotmentRecord.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Allotment record not found")

    if payload.shares_allotted > rec.shares_applied:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="shares_allotted cannot exceed shares_applied",
        )

    rec.allotment_status = payload.allotment_status
    rec.allotment_date = payload.allotment_date or rec.allotment_date
    rec.shares_allotted = payload.shares_allotted
    unit_price = rec.ipo.issue_price or rec.application.bid_price
    computed_utilized = round(payload.shares_allotted * unit_price, 2)
    rec.amount_utilized = payload.amount_utilized if payload.amount_utilized is not None else computed_utilized
    rec.amount_refunded = (
        payload.amount_refunded
        if payload.amount_refunded is not None
        else round(max(0.0, rec.application.application_amount - rec.amount_utilized), 2)
    )
    rec.registrar_ref = payload.registrar_ref
    rec.source = payload.source
    rec.notes = payload.notes

    # Sync linked application status
    if payload.allotment_status in ("ALLOTTED", "PARTIALLY_ALLOTTED", "NOT_ALLOTTED"):
        rec.application.application_status = payload.allotment_status

    db.commit()
    db.refresh(rec)
    return serialize_allotment(rec)
