from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class FinancialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    fiscal_year: str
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


class GmpHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    gmp_value: float
    kostak_rate: Optional[float] = None
    subject_to_sauda: Optional[float] = None
    source: str
    notes: Optional[str] = None
    recorded_at: datetime


class SubscriptionHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    day_label: str
    rii: Optional[float] = None
    nii: Optional[float] = None
    qib: Optional[float] = None
    employee: Optional[float] = None
    shareholder: Optional[float] = None
    total: Optional[float] = None
    source: str
    recorded_at: datetime


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    doc_type: str
    title: str
    url: str
    published_date: Optional[date] = None


class IPOSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    company_name: str
    ipo_name: str
    logo_initials: str
    logo_color: str
    logo_url: Optional[str] = None
    category: str
    status: str
    industry: str
    fresh_issue_cr: Optional[float] = None
    ofs_cr: Optional[float] = None
    total_issue_size_cr: Optional[float] = None
    price_band_min: Optional[float] = None
    price_band_max: Optional[float] = None
    lot_size: Optional[int] = None
    min_investment: Optional[float] = None
    issue_price: Optional[float] = None
    listing_price: Optional[float] = None
    current_market_price: Optional[float] = None
    price_is_delayed: bool = True
    price_updated_at: Optional[datetime] = None
    has_employee_category: bool
    has_shareholder_category: bool
    employee_discount: Optional[float] = None
    open_date: Optional[date] = None
    close_date: Optional[date] = None
    allotment_date: Optional[date] = None
    refund_date: Optional[date] = None
    listing_date: Optional[date] = None
    current_gmp: Optional[float] = None
    previous_gmp: Optional[float] = None
    gmp_change: Optional[float] = None
    gmp_percent: Optional[float] = None
    estimated_listing_price: Optional[float] = None
    gmp_source: Optional[str] = None
    gmp_updated_at: Optional[datetime] = None
    total_subscription: Optional[float] = None
    rii_subscription: Optional[float] = None
    nii_subscription: Optional[float] = None
    qib_subscription: Optional[float] = None
    employee_subscription: Optional[float] = None
    shareholder_subscription: Optional[float] = None
    shares_offered: Optional[int] = None
    shares_bid: Optional[int] = None
    subscription_source: Optional[str] = None
    subscription_updated_at: Optional[datetime] = None
    listing_gain_pct: Optional[float] = None
    registrar_name: Optional[str] = None
    registrar_url: Optional[str] = None
    nse_info_url: Optional[str] = None
    bse_info_url: Optional[str] = None
    prospectus_url: Optional[str] = None
    exchanges: List[str]
    data_source: str
    is_demo_data: bool = False
    is_verified: bool = False
    is_delayed_data: bool = True
    source_updated_at: Optional[datetime] = None
    last_synced_at: Optional[datetime] = None
    is_watchlisted: bool = False


class IPODetailOut(IPOSummaryOut):
    description: str
    business_model: Optional[str] = None
    website: Optional[str] = None
    promoters: List[str]
    lead_managers: List[str]
    strengths: List[str] = []
    risks: List[str] = []
    symbol_nse: Optional[str] = None
    symbol_bse: Optional[str] = None
    isin: Optional[str] = None
    issue_type: str
    face_value: Optional[float] = None
    demat_credit_date: Optional[date] = None
    financials: List[FinancialOut] = []
    gmp_history: List[GmpHistoryOut] = []
    subscription_history: List[SubscriptionHistoryOut] = []
    documents: List[DocumentOut] = []


class IPOCreateUpdate(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=200)
    ipo_name: str = Field(..., min_length=2, max_length=200)
    slug: Optional[str] = None
    logo_initials: str = Field("IP", max_length=4)
    logo_color: str = Field("#2563EB", max_length=16)
    category: str = Field(..., pattern="^(MAINBOARD|SME)$")
    status: str = Field(..., pattern="^(UPCOMING|ONGOING|CLOSED|LISTED)$")
    industry: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=5)
    business_model: Optional[str] = None
    website: Optional[str] = None
    promoters: List[str] = []
    registrar_name: Optional[str] = None
    registrar_url: Optional[str] = None
    lead_managers: List[str] = []
    exchanges: List[str] = ["NSE", "BSE"]
    symbol_nse: Optional[str] = None
    symbol_bse: Optional[str] = None
    issue_type: str = "Book Built"
    fresh_issue_cr: Optional[float] = Field(None, ge=0)
    ofs_cr: Optional[float] = Field(None, ge=0)
    total_issue_size_cr: Optional[float] = Field(None, ge=0)
    price_band_min: Optional[float] = Field(None, gt=0)
    price_band_max: Optional[float] = Field(None, gt=0)
    face_value: Optional[float] = Field(None, gt=0)
    lot_size: Optional[int] = Field(None, gt=0)
    issue_price: Optional[float] = Field(None, gt=0)
    listing_price: Optional[float] = Field(None, gt=0)
    current_market_price: Optional[float] = Field(None, gt=0)
    has_employee_category: bool = False
    has_shareholder_category: bool = False
    employee_discount: Optional[float] = Field(None, ge=0)
    open_date: Optional[date] = None
    close_date: Optional[date] = None
    allotment_date: Optional[date] = None
    refund_date: Optional[date] = None
    demat_credit_date: Optional[date] = None
    listing_date: Optional[date] = None
    data_source: str = "ADMIN_MANUAL"
    is_demo_data: bool = False
    is_verified: bool = True
