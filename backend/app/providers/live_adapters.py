"""Credential-gated adapters for Subscription, Financials, Listing Prices, and Allotment.

Rules:
- Never scrape websites that prohibit automated access.
- Never invent credentials or fabricate market prices/GMP/financials.
- Return `is_configured=False` with transparent instructions when API keys are missing.
"""
from datetime import datetime, timezone

from app.core.config import get_settings
from app.providers.base import (
    AllotmentDataProvider,
    FinancialDataProvider,
    ListingPriceProvider,
    ProviderResult,
    SubscriptionDataProvider,
)


class AuthorizedSubscriptionProvider(SubscriptionDataProvider):
    provider_key = "nse_india"
    display_name = "NSE / Authorized Subscription Feed"

    def is_configured(self) -> bool:
        s = get_settings()
        return bool(s.NSE_API_BASE_URL.strip() and s.NSE_API_KEY.strip())

    def fetch_subscription(self, identifier: str) -> ProviderResult:
        now = datetime.now(timezone.utc)
        if not self.is_configured():
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=None,
                message="Category-wise subscription feed requires NSE_API_BASE_URL + NSE_API_KEY (or authorized vendor feed).",
            )
        return ProviderResult(
            source=self.display_name,
            is_configured=True,
            is_live=False,
            is_delayed=True,
            fetched_at=now,
            data=None,
            message="Adapter configured; map vendor response fields in live_adapters.py.",
        )


class AuthorizedFinancialDataProvider(FinancialDataProvider):
    provider_key = "sebi_financials"
    display_name = "Company Financials (SEBI Filings / Authorized API)"

    def is_configured(self) -> bool:
        s = get_settings()
        return bool(s.AUTHORIZED_FINANCIALS_API_URL.strip() and s.AUTHORIZED_FINANCIALS_API_KEY.strip())

    def fetch_financials(self, identifier: str) -> ProviderResult:
        now = datetime.now(timezone.utc)
        if not self.is_configured():
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=None,
                message="Financial data currently unavailable via API. Configure AUTHORIZED_FINANCIALS_API_URL / KEY or enter verified DRHP/RHP figures manually in Admin.",
            )
        return ProviderResult(
            source=self.display_name,
            is_configured=True,
            is_live=False,
            is_delayed=True,
            fetched_at=now,
            data=None,
            message="Authorized financials adapter configured.",
        )


class AuthorizedListingPriceProvider(ListingPriceProvider):
    provider_key = "listing_price_api"
    display_name = "Authorized Listing & Market Price API"

    def is_configured(self) -> bool:
        s = get_settings()
        return bool(s.AUTHORIZED_MARKET_DATA_API_URL.strip() and s.AUTHORIZED_MARKET_DATA_API_KEY.strip())

    def fetch_listing_price(self, symbol: str, exchange: str = "NSE") -> ProviderResult:
        now = datetime.now(timezone.utc)
        if not self.is_configured():
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=None,
                message="Live listing/CMP prices unavailable. Set AUTHORIZED_MARKET_DATA_API_URL & AUTHORIZED_MARKET_DATA_API_KEY (or DALALOS_API_KEY for BSE listing close).",
            )
        return ProviderResult(
            source=self.display_name,
            is_configured=True,
            is_live=False,
            is_delayed=True,
            fetched_at=now,
            data=None,
            message="Market price adapter configured.",
        )


class RegistrarAllotmentProvider(AllotmentDataProvider):
    provider_key = "registrar_allotment"
    display_name = "IPO Registrar Allotment Verification"

    def is_configured(self) -> bool:
        s = get_settings()
        return bool(s.REGISTRAR_STATUS_API_URL.strip() and s.REGISTRAR_STATUS_API_KEY.strip())

    def check_status(self, ipo_slug: str, pan_hash: str) -> ProviderResult:
        now = datetime.now(timezone.utc)
        if not self.is_configured():
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=None,
                message="Automatic allotment checking is unavailable without an authorized registrar API. Verify on the official registrar portal and record manually.",
            )
        return ProviderResult(
            source=self.display_name,
            is_configured=True,
            is_live=False,
            is_delayed=False,
            fetched_at=now,
            data=None,
            message="Authorized registrar adapter configured.",
        )
