from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PortfolioTransactionCreate(BaseModel):
    ipo_id: str
    applicant_profile_id: Optional[str] = None
    application_id: Optional[str] = None
    allotted_shares: int = Field(..., ge=1)
    sold_shares: int = Field(0, ge=0)
    issue_price: float = Field(..., gt=0)
    listing_price: Optional[float] = Field(None, gt=0)
    selling_price: Optional[float] = Field(None, gt=0)
    purchase_date: date
    selling_date: Optional[date] = None
    brokerage: float = Field(0.0, ge=0)
    taxes_and_charges: float = Field(0.0, ge=0)
    notes: Optional[str] = None


class PortfolioTransactionUpdate(BaseModel):
    sold_shares: Optional[int] = Field(None, ge=0)
    listing_price: Optional[float] = Field(None, gt=0)
    selling_price: Optional[float] = Field(None, gt=0)
    selling_date: Optional[date] = None
    brokerage: Optional[float] = Field(None, ge=0)
    taxes_and_charges: Optional[float] = Field(None, ge=0)
    notes: Optional[str] = None


class PortfolioTransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ipo_id: str
    ipo_name: str
    ipo_slug: str
    ipo_category: str
    applicant_profile_id: Optional[str] = None
    applicant_name: Optional[str] = None
    allotted_shares: int
    sold_shares: int
    remaining_shares: int
    issue_price: float
    listing_price: Optional[float] = None
    current_market_price: Optional[float] = None
    selling_price: Optional[float] = None
    purchase_date: date
    selling_date: Optional[date] = None
    brokerage: float
    taxes_and_charges: float
    gross_investment: float
    cost_of_sold: float
    gross_sale_value: float
    gross_pnl: float
    net_realized_pnl: float
    unrealized_pnl: float
    total_pnl: float
    return_pct: float
    listing_gain_pct: Optional[float] = None
    notes: Optional[str] = None
    created_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ipo_id: Optional[str] = None
    notification_type: str
    title: str
    message: str
    severity: str
    is_read: bool
    created_at: datetime


class UserAlertCreate(BaseModel):
    ipo_id: str
    alert_type: str = Field(..., pattern="^(GMP_ABOVE|GMP_BELOW|SUB_ABOVE|LISTING_DAY|ALLOTMENT_DATE)$")
    threshold_value: float = Field(0.0)
    notes: Optional[str] = Field(None, max_length=255)


class UserAlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ipo_id: str
    ipo_name: str
    ipo_slug: str
    alert_type: str
    threshold_value: float
    is_active: bool
    is_triggered: bool
    triggered_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime


class GmpRecordCreate(BaseModel):
    gmp_value: float
    kostak_rate: Optional[float] = None
    subject_to_sauda: Optional[float] = None
    source: str = "ADMIN_MANUAL (Unofficial)"
    notes: Optional[str] = None


class SubscriptionRecordCreate(BaseModel):
    day_label: str = Field(..., min_length=2, max_length=20)
    rii: float = Field(0.0, ge=0)
    nii: float = Field(0.0, ge=0)
    qib: float = Field(0.0, ge=0)
    employee: Optional[float] = Field(None, ge=0)
    shareholder: Optional[float] = Field(None, ge=0)
    total: float = Field(0.0, ge=0)
    source: str = "ADMIN_MANUAL"


class FinancialRecordCreate(BaseModel):
    fiscal_year: str = Field(..., min_length=2, max_length=20)
    revenue_cr: float
    ebitda_cr: float
    pat_cr: float
    eps: Optional[float] = None
    net_worth_cr: Optional[float] = None
    total_assets_cr: Optional[float] = None
    debt_cr: Optional[float] = None
    roe_pct: Optional[float] = None
    roce_pct: Optional[float] = None
    pe_ratio: Optional[float] = None


class DocumentRecordCreate(BaseModel):
    doc_type: str = Field(..., pattern="^(DRHP|RHP|PROSPECTUS|FINANCIALS|ANCHOR)$")
    title: str = Field(..., min_length=2, max_length=200)
    url: str = Field(..., min_length=5, max_length=500)
    published_date: Optional[date] = None
