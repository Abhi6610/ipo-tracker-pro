from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class ProviderResult:
    source: str
    is_configured: bool
    is_live: bool
    is_delayed: bool
    is_preview: bool = False
    fetched_at: Optional[datetime] = None
    data: Any = None
    message: str = ""
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class IPODataProvider(ABC):
    provider_key: str
    display_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def fetch_ipos(self) -> ProviderResult:
        raise NotImplementedError

    @abstractmethod
    def test_connection(self) -> ProviderResult:
        raise NotImplementedError


class GMPDataProvider(ABC):
    provider_key: str
    display_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def fetch_gmp(self, identifier: str) -> ProviderResult:
        raise NotImplementedError


class SubscriptionDataProvider(ABC):
    provider_key: str
    display_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def fetch_subscription(self, identifier: str) -> ProviderResult:
        raise NotImplementedError


class FinancialDataProvider(ABC):
    provider_key: str
    display_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def fetch_financials(self, identifier: str) -> ProviderResult:
        raise NotImplementedError


class ListingPriceProvider(ABC):
    provider_key: str
    display_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def fetch_listing_price(self, symbol: str, exchange: str = "NSE") -> ProviderResult:
        raise NotImplementedError


class AllotmentDataProvider(ABC):
    provider_key: str
    display_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def check_status(self, ipo_slug: str, pan_hash: str) -> ProviderResult:
        raise NotImplementedError
