from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

ALLOWED_STATUSES = "^(DRAFT|SUBMITTED|PENDING|MANDATE_APPROVED|MANDATE_PENDING|MANDATE_EXPIRED|REJECTED|ALLOTTED|PARTIALLY_ALLOTTED|NOT_ALLOTTED)$"
ALLOWED_CATEGORIES = "^(RII|SHNI|BHNI|NII|QIB|EMPLOYEE|SHAREHOLDER)$"


class ApplicationCreate(BaseModel):
    ipo_id: str
    applicant_profile_id: str
    demat_account_id: str
    application_date: date
    investor_category: str = Field("RII", pattern=ALLOWED_CATEGORIES)
    lots: int = Field(..., ge=1, le=5000)
    bid_price: float = Field(..., gt=0)
    upi_mandate_status: str = Field("PENDING", max_length=30)
    application_status: str = Field("SUBMITTED", pattern=ALLOWED_STATUSES)
    exchange_ref_number: Optional[str] = Field(None, max_length=80)
    notes: Optional[str] = None
    allow_multiple_categories: bool = False


class ApplicationUpdate(BaseModel):
    application_date: Optional[date] = None
    investor_category: Optional[str] = Field(None, pattern=ALLOWED_CATEGORIES)
    lots: Optional[int] = Field(None, ge=1, le=5000)
    bid_price: Optional[float] = Field(None, gt=0)
    upi_mandate_status: Optional[str] = Field(None, max_length=30)
    application_status: Optional[str] = Field(None, pattern=ALLOWED_STATUSES)
    exchange_ref_number: Optional[str] = Field(None, max_length=80)
    notes: Optional[str] = None


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ipo_id: str
    ipo_name: str
    ipo_slug: str
    ipo_status: str
    ipo_category: str
    lot_size: int
    listing_date: Optional[date] = None
    applicant_profile_id: str
    applicant_name: str
    relationship_label: str
    pan_masked: str
    demat_account_id: str
    broker_name: str
    demat_masked: str
    application_date: date
    investor_category: str
    lots: int
    shares_applied: int
    bid_price: float
    application_amount: float
    upi_mandate_status: str
    application_status: str
    exchange_ref_number: Optional[str] = None
    notes: Optional[str] = None
    allotment_status: Optional[str] = None
    shares_allotted: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class AllotmentUpdate(BaseModel):
    allotment_status: str = Field(..., pattern="^(PENDING|ALLOTTED|PARTIALLY_ALLOTTED|NOT_ALLOTTED)$")
    allotment_date: Optional[date] = None
    shares_allotted: int = Field(0, ge=0)
    amount_utilized: Optional[float] = Field(None, ge=0)
    amount_refunded: Optional[float] = Field(None, ge=0)
    registrar_ref: Optional[str] = Field(None, max_length=120)
    source: str = Field("MANUAL_ENTRY", max_length=60)
    notes: Optional[str] = None


class AllotmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    application_id: str
    ipo_id: str
    ipo_name: str
    ipo_slug: str
    registrar_name: Optional[str] = None
    registrar_url: Optional[str] = None
    applicant_name: str
    pan_masked: str
    demat_masked: str
    broker_name: str
    investor_category: str
    application_amount: float
    allotment_status: str
    allotment_date: Optional[date] = None
    shares_applied: int
    shares_allotted: int
    amount_utilized: float
    amount_refunded: float
    registrar_ref: Optional[str] = None
    source: str
    notes: Optional[str] = None
    updated_at: datetime
