"""Documented Upstox Developer API v2 IPO provider & DalalOS REST provider.

Both require user-supplied authorized API credentials in `.env`.
Neither invents data or bypasses authentication.
"""
from datetime import datetime, timezone
from typing import Any, Dict, List

import httpx

from app.core.config import get_settings
from app.providers.base import IPODataProvider, ProviderResult


class UpstoxIPOProvider(IPODataProvider):
    provider_key = "upstox_api"
    display_name = "Upstox Developer API v2"

    def is_configured(self) -> bool:
        return bool(get_settings().UPSTOX_ACCESS_TOKEN.strip())

    def _headers(self) -> dict:
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {get_settings().UPSTOX_ACCESS_TOKEN.strip()}",
        }

    def test_connection(self) -> ProviderResult:
        now = datetime.now(timezone.utc)
        if not self.is_configured():
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                message="Not configured. Set UPSTOX_ACCESS_TOKEN in .env (from Upstox Developer Portal).",
            )
        try:
            with httpx.Client(timeout=get_settings().HTTP_TIMEOUT_SECONDS) as client:
                r = client.get(f"{get_settings().UPSTOX_BASE_URL}/v2/ipos", headers=self._headers(), params={"status": "open"})
                if r.status_code == 200:
                    return ProviderResult(
                        source=self.display_name,
                        is_configured=True,
                        is_live=True,
                        is_delayed=False,
                        fetched_at=now,
                        message="Connected to Upstox IPO API v2.",
                    )
                return ProviderResult(
                    source=self.display_name,
                    is_configured=True,
                    is_live=False,
                    is_delayed=True,
                    fetched_at=now,
                    error=f"HTTP {r.status_code}: {r.text[:200]}",
                    message="Upstox API authentication failed.",
                )
        except Exception as exc:
            return ProviderResult(
                source=self.display_name,
                is_configured=True,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                error=str(exc),
                message="Upstox API request failed.",
            )

    def fetch_ipos(self) -> ProviderResult:
        now = datetime.now(timezone.utc)
        if not self.is_configured():
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=[],
                message="UPSTOX_ACCESS_TOKEN not configured.",
            )
        # Documented endpoint GET /v2/ipos?status=upcoming|open|closed|listed
        items: List[Dict[str, Any]] = []
        errors: List[str] = []
        with httpx.Client(timeout=get_settings().HTTP_TIMEOUT_SECONDS) as client:
            for st in ("open", "upcoming", "closed", "listed"):
                try:
                    r = client.get(f"{get_settings().UPSTOX_BASE_URL}/v2/ipos", headers=self._headers(), params={"status": st})
                    if r.status_code != 200:
                        errors.append(f"{st}: HTTP {r.status_code}")
                        continue
                    payload = r.json()
                    for row in payload.get("data") or []:
                        items.append(row)
                except Exception as exc:
                    errors.append(f"{st}: {exc}")
        return ProviderResult(
            source=self.display_name,
            is_configured=True,
            is_live=bool(items),
            is_delayed=False,
            fetched_at=now,
            data=items,
            error="; ".join(errors) if errors else None,
            message=f"Retrieved {len(items)} raw records from Upstox v2 API.",
        )


class DalalOSIPOProvider(IPODataProvider):
    provider_key = "dalalos_api"
    display_name = "DalalOS BSE Public Issue API"

    def is_configured(self) -> bool:
        return bool(get_settings().DALALOS_API_KEY.strip())

    def test_connection(self) -> ProviderResult:
        now = datetime.now(timezone.utc)
        if not self.is_configured():
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                message="Not configured. Create a key at https://dalalos.in and set DALALOS_API_KEY in .env.",
            )
        try:
            headers = {"Authorization": f"Bearer {get_settings().DALALOS_API_KEY.strip()}", "Accept": "application/json"}
            with httpx.Client(timeout=get_settings().HTTP_TIMEOUT_SECONDS) as client:
                r = client.get(f"{get_settings().DALALOS_BASE_URL}/v1/ipos", headers=headers)
                if r.status_code == 200:
                    return ProviderResult(
                        source=self.display_name,
                        is_configured=True,
                        is_live=True,
                        is_delayed=True,
                        fetched_at=now,
                        message="Connected to DalalOS REST API.",
                    )
                return ProviderResult(
                    source=self.display_name,
                    is_configured=True,
                    is_live=False,
                    is_delayed=True,
                    fetched_at=now,
                    error=f"HTTP {r.status_code}: {r.text[:200]}",
                    message="DalalOS API request rejected.",
                )
        except Exception as exc:
            return ProviderResult(
                source=self.display_name,
                is_configured=True,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                error=str(exc),
                message="DalalOS connection error.",
            )

    def fetch_ipos(self) -> ProviderResult:
        now = datetime.now(timezone.utc)
        if not self.is_configured():
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=[],
                message="DALALOS_API_KEY not configured.",
            )
        return self.test_connection()
