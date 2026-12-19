from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.core.security import (
    encrypt_sensitive_field,
    hash_identifier_for_uniqueness,
    mask_demat,
    mask_pan,
    mask_upi,
    validate_pan_format,
)
from app.database.session import get_db
from app.models.entities import ApplicantProfile, DematAccount, IPOApplication, User
from app.schemas.applicant import (
    ApplicantProfileCreate,
    ApplicantProfileOut,
    ApplicantProfileUpdate,
    DematAccountCreate,
    DematAccountOut,
    DematAccountUpdate,
)

router = APIRouter(prefix="/applicants", tags=["Applicants & Demat Accounts"])


def _serialize_applicant(prof: ApplicantProfile, app_count: int = 0) -> dict:
    return {
        "id": prof.id,
        "full_name": prof.full_name,
        "relationship_label": prof.relationship_label,
        "pan_masked": prof.pan_masked,
        "notes": prof.notes,
        "is_active": prof.is_active,
        "demat_accounts": [
            {
                "id": d.id,
                "applicant_profile_id": d.applicant_profile_id,
                "broker_id": d.broker_id,
                "broker_name": d.broker_name,
                "depository_type": d.depository_type,
                "dp_id": d.dp_id,
                "demat_masked": d.demat_masked,
                "upi_id_masked": d.upi_id_masked,
                "is_primary": d.is_primary,
                "is_active": d.is_active,
                "created_at": d.created_at,
            }
            for d in prof.demat_accounts
        ],
        "application_count": app_count,
        "created_at": prof.created_at,
    }


@router.get("", response_model=list[ApplicantProfileOut])
def list_applicants(
    include_inactive: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = (
        db.query(ApplicantProfile)
        .options(joinedload(ApplicantProfile.demat_accounts))
        .filter(ApplicantProfile.user_id == current_user.id)
    )
    if not include_inactive:
        q = q.filter(ApplicantProfile.is_active.is_(True))
    profiles = q.order_by(ApplicantProfile.created_at).all()

    app_counts = {}
    for (aid,) in db.query(IPOApplication.applicant_profile_id).filter(IPOApplication.user_id == current_user.id).all():
        app_counts[aid] = app_counts.get(aid, 0) + 1

    return [_serialize_applicant(p, app_counts.get(p.id, 0)) for p in profiles]


@router.post("", response_model=ApplicantProfileOut, status_code=status.HTTP_201_CREATED)
def create_applicant(
    payload: ApplicantProfileCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pan_clean = payload.pan.strip().upper().replace(" ", "")
    if not validate_pan_format(pan_clean):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PAN format. Expected format: ABCDE1234F (5 letters, 4 digits, 1 letter).",
        )
    pan_hash = hash_identifier_for_uniqueness(pan_clean)
    dup = (
        db.query(ApplicantProfile)
        .filter(ApplicantProfile.user_id == current_user.id, ApplicantProfile.pan_hash == pan_hash)
        .first()
    )
    if dup:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An applicant profile with this PAN already exists in your account.",
        )

    prof = ApplicantProfile(
        user_id=current_user.id,
        full_name=payload.full_name.strip(),
        relationship_label=payload.relationship_label.strip(),
        pan_masked=mask_pan(pan_clean),
        pan_hash=pan_hash,
        pan_encrypted=encrypt_sensitive_field(pan_clean),
        notes=payload.notes,
        is_active=True,
    )
    db.add(prof)
    db.commit()
    db.refresh(prof)
    return _serialize_applicant(prof, 0)


@router.put("/{applicant_id}", response_model=ApplicantProfileOut)
def update_applicant(
    applicant_id: str,
    payload: ApplicantProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prof = (
        db.query(ApplicantProfile)
        .options(joinedload(ApplicantProfile.demat_accounts))
        .filter(ApplicantProfile.id == applicant_id, ApplicantProfile.user_id == current_user.id)
        .first()
    )
    if not prof:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant profile not found")

    if payload.full_name is not None:
        prof.full_name = payload.full_name.strip()
    if payload.relationship_label is not None:
        prof.relationship_label = payload.relationship_label.strip()
    if payload.notes is not None:
        prof.notes = payload.notes
    if payload.is_active is not None:
        prof.is_active = payload.is_active
    if payload.pan is not None:
        pan_clean = payload.pan.strip().upper().replace(" ", "")
        if not validate_pan_format(pan_clean):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid PAN format.")
        pan_hash = hash_identifier_for_uniqueness(pan_clean)
        dup = (
            db.query(ApplicantProfile)
            .filter(
                ApplicantProfile.user_id == current_user.id,
                ApplicantProfile.pan_hash == pan_hash,
                ApplicantProfile.id != prof.id,
            )
            .first()
        )
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="PAN already registered to another applicant.")
        prof.pan_masked = mask_pan(pan_clean)
        prof.pan_hash = pan_hash
        prof.pan_encrypted = encrypt_sensitive_field(pan_clean)

    db.commit()
    db.refresh(prof)
    count = db.query(IPOApplication).filter(IPOApplication.applicant_profile_id == prof.id).count()
    return _serialize_applicant(prof, count)


@router.delete("/{applicant_id}")
def deactivate_applicant(
    applicant_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prof = (
        db.query(ApplicantProfile)
        .filter(ApplicantProfile.id == applicant_id, ApplicantProfile.user_id == current_user.id)
        .first()
    )
    if not prof:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant profile not found")
    prof.is_active = False
    db.commit()
    return {"id": prof.id, "is_active": False, "message": "Applicant profile deactivated"}


@router.post("/demat", response_model=DematAccountOut, status_code=status.HTTP_201_CREATED)
def create_demat_account(
    payload: DematAccountCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prof = (
        db.query(ApplicantProfile)
        .filter(ApplicantProfile.id == payload.applicant_profile_id, ApplicantProfile.user_id == current_user.id)
        .first()
    )
    if not prof:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant profile not found")

    cleaned = payload.demat_number.strip().upper().replace(" ", "")
    demat_hash = hash_identifier_for_uniqueness(cleaned)
    dup = (
        db.query(DematAccount)
        .filter(DematAccount.user_id == current_user.id, DematAccount.demat_hash == demat_hash)
        .first()
    )
    if dup:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This Demat account is already added.")

    upi_clean = payload.upi_id.strip() if payload.upi_id else None
    demat = DematAccount(
        user_id=current_user.id,
        applicant_profile_id=prof.id,
        broker_id=payload.broker_id,
        broker_name=payload.broker_name.strip(),
        depository_type=payload.depository_type,
        dp_id=payload.dp_id.strip().upper() if payload.dp_id else None,
        demat_masked=mask_demat(cleaned),
        demat_hash=demat_hash,
        demat_encrypted=encrypt_sensitive_field(cleaned),
        upi_id_encrypted=encrypt_sensitive_field(upi_clean) if upi_clean else None,
        upi_id_masked=mask_upi(upi_clean) if upi_clean else None,
        is_primary=payload.is_primary,
        is_active=True,
    )
    if payload.is_primary:
        db.query(DematAccount).filter(
            DematAccount.applicant_profile_id == prof.id, DematAccount.user_id == current_user.id
        ).update({"is_primary": False})

    db.add(demat)
    db.commit()
    db.refresh(demat)
    return demat


@router.put("/demat/{demat_id}", response_model=DematAccountOut)
def update_demat_account(
    demat_id: str,
    payload: DematAccountUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    demat = (
        db.query(DematAccount)
        .filter(DematAccount.id == demat_id, DematAccount.user_id == current_user.id)
        .first()
    )
    if not demat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demat account not found")

    if payload.broker_id is not None:
        demat.broker_id = payload.broker_id
    if payload.broker_name is not None:
        demat.broker_name = payload.broker_name.strip()
    if payload.depository_type is not None:
        demat.depository_type = payload.depository_type
    if payload.dp_id is not None:
        demat.dp_id = payload.dp_id.strip().upper() or None
    if payload.is_active is not None:
        demat.is_active = payload.is_active
    if payload.is_primary is not None:
        if payload.is_primary:
            db.query(DematAccount).filter(
                DematAccount.applicant_profile_id == demat.applicant_profile_id,
                DematAccount.id != demat.id,
            ).update({"is_primary": False})
        demat.is_primary = payload.is_primary
    if payload.demat_number is not None:
        cleaned = payload.demat_number.strip().upper().replace(" ", "")
        d_hash = hash_identifier_for_uniqueness(cleaned)
        dup = (
            db.query(DematAccount)
            .filter(
                DematAccount.user_id == current_user.id,
                DematAccount.demat_hash == d_hash,
                DematAccount.id != demat.id,
            )
            .first()
        )
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Demat number already exists.")
        demat.demat_masked = mask_demat(cleaned)
        demat.demat_hash = d_hash
        demat.demat_encrypted = encrypt_sensitive_field(cleaned)
    if payload.upi_id is not None:
        upi_clean = payload.upi_id.strip()
        demat.upi_id_encrypted = encrypt_sensitive_field(upi_clean) if upi_clean else None
        demat.upi_id_masked = mask_upi(upi_clean) if upi_clean else None

    db.commit()
    db.refresh(demat)
    return demat


@router.delete("/demat/{demat_id}")
def deactivate_demat_account(
    demat_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    demat = (
        db.query(DematAccount)
        .filter(DematAccount.id == demat_id, DematAccount.user_id == current_user.id)
        .first()
    )
    if not demat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demat account not found")
    demat.is_active = False
    db.commit()
    return {"id": demat.id, "is_active": False}
