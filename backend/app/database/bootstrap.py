"""Production-safe database bootstrapper.

Seeds ONLY real reference metadata (Indian brokers, provider registry entries,
and initial administrator account from environment variables).

NEVER inserts fake IPOs, fake GMP, fake subscription numbers, fake financials,
fake allotment outcomes, or fake portfolio transactions.
"""
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.entities import AdminUser, Broker, DataSource, User


def bootstrap_reference_data(db: Session) -> None:
    settings = get_settings()

    # 1. Real Indian Brokers reference list
    brokers_data = [
        ("Zerodha", "ZERODHA", "CDSL", "https://zerodha.com"),
        ("Groww", "GROWW", "CDSL", "https://groww.in"),
        ("Upstox", "UPSTOX", "CDSL", "https://upstox.com"),
        ("Angel One", "ANGELONE", "CDSL", "https://www.angelone.in"),
        ("ICICI Direct", "ICICIDIRECT", "NSDL", "https://www.icicidirect.com"),
        ("HDFC Securities", "HDFCSEC", "NSDL", "https://www.hdfcsec.com"),
        ("Kotak Neo", "KOTAKNEO", "NSDL", "https://www.kotaksecurities.com"),
        ("SBI Securities", "SBISEC", "CDSL", "https://www.sbisecurities.in"),
        ("Dhan", "DHAN", "CDSL", "https://dhan.co"),
        ("5paisa", "5PAISA", "CDSL", "https://www.5paisa.com"),
    ]
    for name, code, dep, web in brokers_data:
        if not db.query(Broker).filter(Broker.code == code).first():
            db.add(Broker(name=name, code=code, default_depository=dep, website=web))

    # 2. Modular Data Sources Registry
    sources_data = [
        (
            "IPOAlerts.in REST API",
            "ipoalerts",
            "IPO_INFO",
            "LIVE_FULL" if settings.IPOALERTS_API_KEY.strip() else "LIVE_PREVIEW",
            "ACTIVE",
            "https://api.ipoalerts.in/ipos",
            False,
            False,
            "Real Indian IPO feed. Without IPOALERTS_API_KEY returns 1 live IPO per status; with key returns full paginated listings.",
        ),
        (
            "IPOAlerts.in GMP Timeseries",
            "ipoalerts_gmp",
            "GMP",
            "AUTHORIZED_API" if (settings.IPOALERTS_API_KEY.strip() and settings.IPOALERTS_ENABLE_GMP) else "UNCONFIGURED",
            "ACTIVE" if (settings.IPOALERTS_API_KEY.strip() and settings.IPOALERTS_ENABLE_GMP) else "UNCONFIGURED",
            "https://api.ipoalerts.in/ipos/{id}/gmp",
            True,
            False,
            "Unofficial & speculative GMP timeseries (requires IPOALERTS_API_KEY + Pro GMP addon + IPOALERTS_ENABLE_GMP=true).",
        ),
        (
            "Upstox Developer API v2",
            "upstox_api",
            "IPO_INFO",
            "AUTHORIZED_API" if settings.UPSTOX_ACCESS_TOKEN.strip() else "UNCONFIGURED",
            "ACTIVE" if settings.UPSTOX_ACCESS_TOKEN.strip() else "UNCONFIGURED",
            "https://api.upstox.com/v2/ipos",
            True,
            True,
            "Authorized broker IPO catalog, lot sizes, timelines, registrars & total subscription. Set UPSTOX_ACCESS_TOKEN.",
        ),
        (
            "DalalOS BSE Public Issue API",
            "dalalos_api",
            "LISTING_PRICE",
            "AUTHORIZED_API" if settings.DALALOS_API_KEY.strip() else "UNCONFIGURED",
            "ACTIVE" if settings.DALALOS_API_KEY.strip() else "UNCONFIGURED",
            "https://mcp.dalalos.in/v1/ipos",
            True,
            True,
            "BSE public-issue feed & listing-day closing price. Set DALALOS_API_KEY.",
        ),
        (
            "NSE / Authorized Category Subscription Feed",
            "nse_india",
            "SUBSCRIPTION",
            "AUTHORIZED_API" if (settings.NSE_API_BASE_URL.strip() and settings.NSE_API_KEY.strip()) else "UNCONFIGURED",
            "ACTIVE" if (settings.NSE_API_BASE_URL.strip() and settings.NSE_API_KEY.strip()) else "UNCONFIGURED",
            None,
            True,
            True,
            "Category-wise RII/NII/QIB subscription feed. Requires authorized NSE/vendor API credentials.",
        ),
        (
            "Company Financials (SEBI Filings / Authorized API)",
            "sebi_financials",
            "FINANCIALS",
            "AUTHORIZED_API" if (settings.AUTHORIZED_FINANCIALS_API_URL.strip() and settings.AUTHORIZED_FINANCIALS_API_KEY.strip()) else "MANUAL",
            "ACTIVE",
            "https://www.sebi.gov.in",
            False,
            True,
            "Verified company financials from DRHP/RHP filings or authorized financial data API.",
        ),
        (
            "Authorized Listing & CMP Market Data API",
            "listing_price_api",
            "LISTING_PRICE",
            "AUTHORIZED_API" if (settings.AUTHORIZED_MARKET_DATA_API_URL.strip() and settings.AUTHORIZED_MARKET_DATA_API_KEY.strip()) else "UNCONFIGURED",
            "ACTIVE" if (settings.AUTHORIZED_MARKET_DATA_API_URL.strip() and settings.AUTHORIZED_MARKET_DATA_API_KEY.strip()) else "UNCONFIGURED",
            None,
            True,
            True,
            "Live/delayed listing and current market prices. Configure AUTHORIZED_MARKET_DATA_API_URL & KEY.",
        ),
        (
            "IPO Registrar Allotment Verification",
            "registrar_allotment",
            "ALLOTMENT",
            "AUTHORIZED_API" if (settings.REGISTRAR_STATUS_API_URL.strip() and settings.REGISTRAR_STATUS_API_KEY.strip()) else "MANUAL",
            "ACTIVE",
            None,
            False,
            True,
            "Manual verification against official registrar portals unless an authorized registrar API is configured.",
        ),
    ]
    for name, key, domain, mode, status, url, req_cred, is_off, desc in sources_data:
        existing = db.query(DataSource).filter(DataSource.provider_key == key).first()
        if not existing:
            db.add(
                DataSource(
                    name=name,
                    provider_key=key,
                    domain=domain,
                    mode=mode,
                    status=status,
                    endpoint_url=url,
                    requires_credentials=req_cred,
                    is_official=is_off,
                    description=desc,
                )
            )
        else:
            existing.mode = mode
            existing.endpoint_url = url
            existing.description = desc

    # 3. Initial Admin Account (from env; no fake investor accounts or fake portfolios)
    admin_user = db.query(User).filter(User.email == settings.DEFAULT_ADMIN_EMAIL).first()
    if not admin_user:
        admin_user = User(
            email=settings.DEFAULT_ADMIN_EMAIL,
            full_name="Platform Administrator",
            password_hash=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
            is_active=True,
            is_verified=True,
            timezone="Asia/Kolkata",
        )
        db.add(admin_user)
        db.flush()

    if not db.query(AdminUser).filter(AdminUser.user_id == admin_user.id).first():
        db.add(AdminUser(user_id=admin_user.id, role="SUPER_ADMIN", permissions=["*"], is_active=True))

    db.commit()
