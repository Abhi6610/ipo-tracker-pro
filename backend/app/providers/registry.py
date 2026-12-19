"""Centralized provider registry wiring all 6 modular data provider categories."""
from typing import Dict, List

from app.core.config import get_settings
from app.providers.ipoalerts_provider import IPOAlertsProvider
from app.providers.live_adapters import (
    AuthorizedFinancialDataProvider,
    AuthorizedListingPriceProvider,
    AuthorizedSubscriptionProvider,
    RegistrarAllotmentProvider,
)
from app.providers.upstox_provider import DalalOSIPOProvider, UpstoxIPOProvider


class DataProviderRegistry:
    def __init__(self) -> None:
        self.ipoalerts = IPOAlertsProvider()
        self.upstox = UpstoxIPOProvider()
        self.dalalos = DalalOSIPOProvider()
        self.subscription = AuthorizedSubscriptionProvider()
        self.financials = AuthorizedFinancialDataProvider()
        self.listing_price = AuthorizedListingPriceProvider()
        self.allotment = RegistrarAllotmentProvider()

    def get_provider_status(self) -> List[Dict]:
        s = get_settings()
        return [
            {
                "provider_key": "ipoalerts",
                "name": "IPOAlerts.in REST API",
                "domain": "IPO_INFO",
                "configured": True,
                "has_api_key": bool(s.IPOALERTS_API_KEY.strip()),
                "mode": "LIVE_FULL" if s.IPOALERTS_API_KEY.strip() else "LIVE_PREVIEW",
                "requires_key": "IPOALERTS_API_KEY",
            },
            {
                "provider_key": "ipoalerts_gmp",
                "name": "IPOAlerts.in GMP Timeseries (Unofficial)",
                "domain": "GMP",
                "configured": bool(s.IPOALERTS_API_KEY.strip() and s.IPOALERTS_ENABLE_GMP),
                "has_api_key": bool(s.IPOALERTS_API_KEY.strip()),
                "mode": "AUTHORIZED_API" if (s.IPOALERTS_API_KEY.strip() and s.IPOALERTS_ENABLE_GMP) else "UNCONFIGURED",
                "requires_key": "IPOALERTS_API_KEY + IPOALERTS_ENABLE_GMP=true",
            },
            {
                "provider_key": "upstox_api",
                "name": "Upstox Developer API v2",
                "domain": "IPO_INFO",
                "configured": self.upstox.is_configured(),
                "has_api_key": self.upstox.is_configured(),
                "mode": "AUTHORIZED_API" if self.upstox.is_configured() else "UNCONFIGURED",
                "requires_key": "UPSTOX_ACCESS_TOKEN",
            },
            {
                "provider_key": "dalalos_api",
                "name": "DalalOS BSE Public Issue API",
                "domain": "LISTING_PRICE",
                "configured": self.dalalos.is_configured(),
                "has_api_key": self.dalalos.is_configured(),
                "mode": "AUTHORIZED_API" if self.dalalos.is_configured() else "UNCONFIGURED",
                "requires_key": "DALALOS_API_KEY",
            },
            {
                "provider_key": "nse_india",
                "name": "NSE / Authorized Category Subscription Feed",
                "domain": "SUBSCRIPTION",
                "configured": self.subscription.is_configured(),
                "has_api_key": self.subscription.is_configured(),
                "mode": "AUTHORIZED_API" if self.subscription.is_configured() else "UNCONFIGURED",
                "requires_key": "NSE_API_BASE_URL + NSE_API_KEY",
            },
            {
                "provider_key": "sebi_financials",
                "name": "Company Financials (SEBI / Authorized API)",
                "domain": "FINANCIALS",
                "configured": self.financials.is_configured(),
                "has_api_key": self.financials.is_configured(),
                "mode": "AUTHORIZED_API" if self.financials.is_configured() else "MANUAL",
                "requires_key": "AUTHORIZED_FINANCIALS_API_URL + AUTHORIZED_FINANCIALS_API_KEY",
            },
            {
                "provider_key": "listing_price_api",
                "name": "Authorized Listing & CMP Market Data API",
                "domain": "LISTING_PRICE",
                "configured": self.listing_price.is_configured(),
                "has_api_key": self.listing_price.is_configured(),
                "mode": "AUTHORIZED_API" if self.listing_price.is_configured() else "UNCONFIGURED",
                "requires_key": "AUTHORIZED_MARKET_DATA_API_URL + AUTHORIZED_MARKET_DATA_API_KEY",
            },
            {
                "provider_key": "registrar_allotment",
                "name": "IPO Registrar Allotment API",
                "domain": "ALLOTMENT",
                "configured": self.allotment.is_configured(),
                "has_api_key": self.allotment.is_configured(),
                "mode": "AUTHORIZED_API" if self.allotment.is_configured() else "MANUAL",
                "requires_key": "REGISTRAR_STATUS_API_URL + REGISTRAR_STATUS_API_KEY",
            },
        ]

    def test_provider(self, provider_key: str):
        if provider_key in ("ipoalerts", "ipoalerts_gmp"):
            return self.ipoalerts.test_connection() if provider_key == "ipoalerts" else self.ipoalerts.fetch_gmp("test")
        if provider_key == "upstox_api":
            return self.upstox.test_connection()
        if provider_key == "dalalos_api":
            return self.dalalos.test_connection()
        if provider_key == "nse_india":
            return self.subscription.fetch_subscription("test")
        if provider_key == "sebi_financials":
            return self.financials.fetch_financials("test")
        if provider_key == "listing_price_api":
            return self.listing_price.fetch_listing_price("TEST")
        if provider_key == "registrar_allotment":
            return self.allotment.check_status("test", "")
        return None


provider_registry = DataProviderRegistry()
