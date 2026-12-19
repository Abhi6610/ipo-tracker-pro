import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ==============================================================================
# 1. users
# ==============================================================================
class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    auth_provider: Mapped[str] = mapped_column(String(30), default="local", nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    notification_preferences: Mapped[dict] = mapped_column(
        JSON,
        default=lambda: {
            "new_ipo": True,
            "opening_tomorrow": True,
            "closing_tomorrow": True,
            "gmp_changed": True,
            "subscription_updated": True,
            "allotment_approaching": True,
            "allotment_available": True,
            "ipo_listed": True,
            "listing_pnl": True,
            "email_enabled": False,
        },
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    applicant_profiles: Mapped[List["ApplicantProfile"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    demat_accounts: Mapped[List["DematAccount"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    applications: Mapped[List["IPOApplication"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    watchlists: Mapped[List["IPOWatchlist"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    portfolio_transactions: Mapped[List["PortfolioTransaction"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    notifications: Mapped[List["Notification"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    alerts: Mapped[List["UserAlert"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    admin_record: Mapped[Optional["AdminUser"]] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")


# ==============================================================================
# 2. brokers
# ==============================================================================
class Broker(Base):
    __tablename__ = "brokers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    default_depository: Mapped[str] = mapped_column(String(10), default="CDSL", nullable=False)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    supports_asba: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    supports_upi: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# ==============================================================================
# 3. applicant_profiles
# ==============================================================================
class ApplicantProfile(Base):
    __tablename__ = "applicant_profiles"
    __table_args__ = (
        UniqueConstraint("user_id", "pan_hash", name="uq_user_applicant_pan_hash"),
        Index("ix_applicant_user_active", "user_id", "is_active"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    relationship_label: Mapped[str] = mapped_column(String(40), default="Self", nullable=False)
    # Never expose plaintext PAN; store masked + HMAC hash + optional Fernet ciphertext
    pan_masked: Mapped[str] = mapped_column(String(16), nullable=False)
    pan_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    pan_encrypted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="applicant_profiles")
    demat_accounts: Mapped[List["DematAccount"]] = relationship(back_populates="applicant_profile", cascade="all, delete-orphan")
    applications: Mapped[List["IPOApplication"]] = relationship(back_populates="applicant_profile")
    portfolio_transactions: Mapped[List["PortfolioTransaction"]] = relationship(back_populates="applicant_profile")


# ==============================================================================
# 4. demat_accounts
# ==============================================================================
class DematAccount(Base):
    __tablename__ = "demat_accounts"
    __table_args__ = (
        CheckConstraint("depository_type IN ('CDSL', 'NSDL')", name="ck_demat_depository_type"),
        UniqueConstraint("user_id", "demat_hash", name="uq_user_demat_hash"),
        Index("ix_demat_user_applicant", "user_id", "applicant_profile_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    applicant_profile_id: Mapped[str] = mapped_column(ForeignKey("applicant_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    broker_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brokers.id", ondelete="SET NULL"), nullable=True)
    broker_name: Mapped[str] = mapped_column(String(120), nullable=False)
    depository_type: Mapped[str] = mapped_column(String(10), nullable=False)  # CDSL or NSDL
    dp_id: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    demat_masked: Mapped[str] = mapped_column(String(32), nullable=False)
    demat_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    demat_encrypted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Optional UPI ID stored separately & encrypted; NEVER store broker passwords, UPI PINs, or bank credentials
    upi_id_encrypted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    upi_id_masked: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="demat_accounts")
    applicant_profile: Mapped["ApplicantProfile"] = relationship(back_populates="demat_accounts")
    broker: Mapped[Optional["Broker"]] = relationship()
    applications: Mapped[List["IPOApplication"]] = relationship(back_populates="demat_account")


# ==============================================================================
# 5. ipos
# ==============================================================================
class IPO(Base):
    __tablename__ = "ipos"
    __table_args__ = (
        CheckConstraint("category IN ('MAINBOARD', 'SME')", name="ck_ipo_category"),
        CheckConstraint("status IN ('UPCOMING', 'ONGOING', 'CLOSED', 'LISTED')", name="ck_ipo_status"),
        Index("ix_ipos_status_category", "status", "category"),
        Index("ix_ipos_open_close", "open_date", "close_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    company_name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    ipo_name: Mapped[str] = mapped_column(String(200), nullable=False)
    logo_initials: Mapped[str] = mapped_column(String(4), default="IP", nullable=False)
    logo_color: Mapped[str] = mapped_column(String(16), default="#2563EB", nullable=False)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    category: Mapped[str] = mapped_column(String(20), nullable=False)  # MAINBOARD | SME
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # UPCOMING | ONGOING | CLOSED | LISTED
    industry: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    business_model: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    promoters: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    registrar_name: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    registrar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    lead_managers: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    exchanges: Mapped[list] = mapped_column(JSON, default=lambda: ["NSE", "BSE"], nullable=False)
    symbol_nse: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    symbol_bse: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)

    # Issue structure (INR in Crores for sizes). Nullable when upstream source does not publish a field.
    issue_type: Mapped[str] = mapped_column(String(40), default="Book Built", nullable=False)
    fresh_issue_cr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ofs_cr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_issue_size_cr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price_band_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price_band_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    face_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    lot_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    min_investment: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    issue_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    listing_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_market_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price_is_delayed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    price_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    has_employee_category: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_shareholder_category: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    employee_discount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Timeline
    open_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    close_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    allotment_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    refund_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    demat_credit_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    listing_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Denormalized latest snapshots (NULL when genuinely unavailable — never invent zeros!)
    current_gmp: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    previous_gmp: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gmp_source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    gmp_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    total_subscription: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rii_subscription: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    nii_subscription: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    qib_subscription: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    employee_subscription: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    shareholder_subscription: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    shares_offered: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    shares_bid: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    subscription_source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    subscription_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Additional real upstream metadata & links
    external_id: Mapped[Optional[str]] = mapped_column(String(120), index=True, nullable=True)
    isin: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    nse_info_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    bse_info_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    prospectus_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    strengths: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    risks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # Provenance & Verification
    data_source: Mapped[str] = mapped_column(String(120), default="UNSPECIFIED", nullable=False)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_delayed_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    financials: Mapped[List["IPOFinancial"]] = relationship(back_populates="ipo", cascade="all, delete-orphan", order_by="IPOFinancial.fiscal_year")
    gmp_history: Mapped[List["IPOGmpHistory"]] = relationship(back_populates="ipo", cascade="all, delete-orphan", order_by="IPOGmpHistory.recorded_at")
    subscription_history: Mapped[List["IPOSubscriptionHistory"]] = relationship(back_populates="ipo", cascade="all, delete-orphan", order_by="IPOSubscriptionHistory.recorded_at")
    documents: Mapped[List["IPODocument"]] = relationship(back_populates="ipo", cascade="all, delete-orphan")
    applications: Mapped[List["IPOApplication"]] = relationship(back_populates="ipo")
    watchlists: Mapped[List["IPOWatchlist"]] = relationship(back_populates="ipo", cascade="all, delete-orphan")


# ==============================================================================
# 6. ipo_financials
# ==============================================================================
class IPOFinancial(Base):
    __tablename__ = "ipo_financials"
    __table_args__ = (UniqueConstraint("ipo_id", "fiscal_year", name="uq_ipo_financial_year"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="CASCADE"), nullable=False, index=True)
    fiscal_year: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g. FY23, FY24, FY25
    revenue_cr: Mapped[float] = mapped_column(Float, nullable=False)
    ebitda_cr: Mapped[float] = mapped_column(Float, nullable=False)
    pat_cr: Mapped[float] = mapped_column(Float, nullable=False)
    eps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    net_worth_cr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_assets_cr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    debt_cr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    roe_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    roce_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pe_ratio: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    ipo: Mapped["IPO"] = relationship(back_populates="financials")


# ==============================================================================
# 7. ipo_gmp_history
# ==============================================================================
class IPOGmpHistory(Base):
    __tablename__ = "ipo_gmp_history"
    __table_args__ = (Index("ix_gmp_ipo_recorded", "ipo_id", "recorded_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="CASCADE"), nullable=False, index=True)
    gmp_value: Mapped[float] = mapped_column(Float, nullable=False)
    kostak_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    subject_to_sauda: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(100), default="MANUAL_ENTRY (Unofficial)", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    ipo: Mapped["IPO"] = relationship(back_populates="gmp_history")


# ==============================================================================
# 8. ipo_subscription_history
# ==============================================================================
class IPOSubscriptionHistory(Base):
    __tablename__ = "ipo_subscription_history"
    __table_args__ = (Index("ix_sub_ipo_recorded", "ipo_id", "recorded_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="CASCADE"), nullable=False, index=True)
    day_label: Mapped[str] = mapped_column(String(20), nullable=False)  # Day 1, Day 2, Day 3
    # Denormalized subscription columns in history can be NULL when only total subscription is reported
    rii: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    nii: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    qib: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    employee: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    shareholder: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(100), default="MANUAL_ENTRY", nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    ipo: Mapped["IPO"] = relationship(back_populates="subscription_history")


# ==============================================================================
# 9. ipo_documents
# ==============================================================================
class IPODocument(Base):
    __tablename__ = "ipo_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="CASCADE"), nullable=False, index=True)
    doc_type: Mapped[str] = mapped_column(String(40), nullable=False)  # DRHP, RHP, PROSPECTUS, FINANCIALS, ANCHOR
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    published_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    ipo: Mapped["IPO"] = relationship(back_populates="documents")


# ==============================================================================
# 10. ipo_applications
# ==============================================================================
APPLICATION_STATUSES = (
    "DRAFT",
    "SUBMITTED",
    "PENDING",
    "MANDATE_APPROVED",
    "MANDATE_PENDING",
    "MANDATE_EXPIRED",
    "REJECTED",
    "ALLOTTED",
    "PARTIALLY_ALLOTTED",
    "NOT_ALLOTTED",
)

INVESTOR_CATEGORIES = ("RII", "SHNI", "BHNI", "NII", "QIB", "EMPLOYEE", "SHAREHOLDER")


class IPOApplication(Base):
    __tablename__ = "ipo_applications"
    __table_args__ = (
        CheckConstraint("lots > 0", name="ck_app_lots_positive"),
        CheckConstraint("shares_applied > 0", name="ck_app_shares_positive"),
        CheckConstraint("bid_price > 0", name="ck_app_bid_price_positive"),
        CheckConstraint("application_amount > 0", name="ck_app_amount_positive"),
        Index("ix_app_user_ipo_applicant", "user_id", "ipo_id", "applicant_profile_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="RESTRICT"), nullable=False, index=True)
    applicant_profile_id: Mapped[str] = mapped_column(ForeignKey("applicant_profiles.id", ondelete="RESTRICT"), nullable=False, index=True)
    demat_account_id: Mapped[str] = mapped_column(ForeignKey("demat_accounts.id", ondelete="RESTRICT"), nullable=False, index=True)

    application_date: Mapped[date] = mapped_column(Date, nullable=False)
    investor_category: Mapped[str] = mapped_column(String(24), default="RII", nullable=False)
    lots: Mapped[int] = mapped_column(Integer, nullable=False)
    shares_applied: Mapped[int] = mapped_column(Integer, nullable=False)
    bid_price: Mapped[float] = mapped_column(Float, nullable=False)
    application_amount: Mapped[float] = mapped_column(Float, nullable=False)
    upi_mandate_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)
    application_status: Mapped[str] = mapped_column(String(30), default="SUBMITTED", nullable=False)
    exchange_ref_number: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="applications")
    ipo: Mapped["IPO"] = relationship(back_populates="applications")
    applicant_profile: Mapped["ApplicantProfile"] = relationship(back_populates="applications")
    demat_account: Mapped["DematAccount"] = relationship(back_populates="applications")
    allotment_record: Mapped[Optional["AllotmentRecord"]] = relationship(back_populates="application", uselist=False, cascade="all, delete-orphan")


# ==============================================================================
# 11. allotment_records
# ==============================================================================
class AllotmentRecord(Base):
    __tablename__ = "allotment_records"
    __table_args__ = (
        CheckConstraint("shares_allotted >= 0", name="ck_allot_shares_nonneg"),
        CheckConstraint("amount_utilized >= 0", name="ck_allot_utilized_nonneg"),
        CheckConstraint("amount_refunded >= 0", name="ck_allot_refunded_nonneg"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    application_id: Mapped[str] = mapped_column(ForeignKey("ipo_applications.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="RESTRICT"), nullable=False, index=True)
    allotment_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)  # PENDING, ALLOTTED, PARTIALLY_ALLOTTED, NOT_ALLOTTED
    allotment_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    shares_applied: Mapped[int] = mapped_column(Integer, nullable=False)
    shares_allotted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    amount_utilized: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    amount_refunded: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    registrar_ref: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source: Mapped[str] = mapped_column(String(60), default="MANUAL_ENTRY", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    application: Mapped["IPOApplication"] = relationship(back_populates="allotment_record")
    ipo: Mapped["IPO"] = relationship()


# ==============================================================================
# 12. ipo_watchlists
# ==============================================================================
class IPOWatchlist(Base):
    __tablename__ = "ipo_watchlists"
    __table_args__ = (UniqueConstraint("user_id", "ipo_id", name="uq_user_ipo_watchlist"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="CASCADE"), nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="watchlists")
    ipo: Mapped["IPO"] = relationship(back_populates="watchlists")


# ==============================================================================
# 13. portfolio_transactions
# ==============================================================================
class PortfolioTransaction(Base):
    __tablename__ = "portfolio_transactions"
    __table_args__ = (
        CheckConstraint("allotted_shares > 0", name="ck_port_allotted_pos"),
        CheckConstraint("sold_shares >= 0", name="ck_port_sold_nonneg"),
        CheckConstraint("sold_shares <= allotted_shares", name="ck_port_sold_lte_allotted"),
        CheckConstraint("issue_price > 0", name="ck_port_issue_price_pos"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="RESTRICT"), nullable=False, index=True)
    applicant_profile_id: Mapped[Optional[str]] = mapped_column(ForeignKey("applicant_profiles.id", ondelete="SET NULL"), nullable=True, index=True)
    application_id: Mapped[Optional[str]] = mapped_column(ForeignKey("ipo_applications.id", ondelete="SET NULL"), nullable=True)

    allotted_shares: Mapped[int] = mapped_column(Integer, nullable=False)
    sold_shares: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    issue_price: Mapped[float] = mapped_column(Float, nullable=False)
    listing_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    selling_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    selling_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    brokerage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    taxes_and_charges: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="portfolio_transactions")
    ipo: Mapped["IPO"] = relationship()
    applicant_profile: Mapped[Optional["ApplicantProfile"]] = relationship(back_populates="portfolio_transactions")


# ==============================================================================
# 14. notifications
# ==============================================================================
class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notif_user_read_created", "user_id", "is_read", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ipo_id: Mapped[Optional[str]] = mapped_column(ForeignKey("ipos.id", ondelete="SET NULL"), nullable=True)
    notification_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="info", nullable=False)  # info, success, warning, danger
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="notifications")


# ==============================================================================
# 15. user_alerts
# ==============================================================================
class UserAlert(Base):
    __tablename__ = "user_alerts"
    __table_args__ = (Index("ix_alerts_user_active", "user_id", "is_active"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ipo_id: Mapped[str] = mapped_column(ForeignKey("ipos.id", ondelete="CASCADE"), nullable=False, index=True)
    alert_type: Mapped[str] = mapped_column(String(40), nullable=False)  # GMP_ABOVE, GMP_BELOW, SUB_ABOVE, LISTING_DAY, ALLOTMENT_DATE
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_triggered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="alerts")
    ipo: Mapped["IPO"] = relationship()


# ==============================================================================
# 16. admin_users
# ==============================================================================
class AdminUser(Base):
    __tablename__ = "admin_users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(40), default="SUPER_ADMIN", nullable=False)  # SUPER_ADMIN, DATA_EDITOR, AUDITOR
    permissions: Mapped[list] = mapped_column(JSON, default=lambda: ["*"], nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="admin_record")


# ==============================================================================
# 17. audit_logs
# ==============================================================================
class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_created", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    admin_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("admin_users.id", ondelete="SET NULL"), nullable=True)
    actor_email: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# ==============================================================================
# 18. data_sources
# ==============================================================================
class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    provider_key: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(40), nullable=False)  # IPO_INFO, GMP, SUBSCRIPTION, FINANCIALS, ALLOTMENT, LISTING_PRICE
    mode: Mapped[str] = mapped_column(String(30), default="DEMO", nullable=False)  # DEMO, MANUAL, AUTHORIZED_API
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", nullable=False)  # ACTIVE, UNCONFIGURED, DEGRADED, DISABLED
    endpoint_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    requires_credentials: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_official: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_success_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# ==============================================================================
# 19. sync_logs
# ==============================================================================
class SyncLog(Base):
    __tablename__ = "sync_logs"
    __table_args__ = (Index("ix_sync_logs_started", "started_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    data_source_id: Mapped[Optional[str]] = mapped_column(ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True)
    provider_key: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # SUCCESS, SKIPPED, FAILED
    records_processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
