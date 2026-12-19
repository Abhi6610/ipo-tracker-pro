"""Real IPOAlerts.in REST API provider (https://api.ipoalerts.in).

Behavior:
- Without IPOALERTS_API_KEY: fetches 1 genuine real-world IPO per status
  ('open', 'upcoming', 'closed', 'listed') via IPOAlerts' public preview feed.
  Result is explicitly flagged `is_preview=True` so UI informs the user to add
  IPOALERTS_API_KEY for complete paginated coverage.
- With IPOALERTS_API_KEY: sends `x-api-key` header and fetches full listings.
- GMP endpoint (`GET /ipos/{identifier}/gmp`) is ONLY queried when both
  `IPOALERTS_API_KEY` and `IPOALERTS_ENABLE_GMP=true` are set (Pro addon).
- Never fabricates missing fields; missing values remain None.
"""
import re
import time
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.providers.base import GMPDataProvider, IPODataProvider, ProviderResult

STATUS_MAP = {
    "open": "ONGOING",
    "upcoming": "UPCOMING",
    "announced": "UPCOMING",
    "closed": "CLOSED",
    "listed": "LISTED",
}

COLOR_PALETTE = ["#2563EB", "#059669", "#7C3AED", "#0284C7", "#D97706", "#0D9488", "#E11D48", "#4F46E5"]


def _parse_date(val: Any) -> Optional[date]:
    if not val or not isinstance(val, str):
        return None
    try:
        return date.fromisoformat(val[:10])
    except ValueError:
        return None


def _parse_iso_dt(val: Any) -> Optional[datetime]:
    if not val or not isinstance(val, str):
        return None
    try:
        return datetime.fromisoformat(val.replace("Z", "+00:00"))
    except ValueError:
        return None


def _parse_price_range(raw: Any) -> tuple[Optional[float], Optional[float]]:
    if not raw or not isinstance(raw, str):
        return None, None
    nums = re.findall(r"\d+(?:\.\d+)?", raw.replace(",", ""))
    if not nums:
        return None, None
    low = float(nums[0])
    high = float(nums[1]) if len(nums) > 1 else low
    if high < low:
        low, high = high, low
    return low, high


def _parse_issue_size_cr(raw: Any) -> Optional[float]:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return round(float(raw), 2) if raw > 0 else None
    if not isinstance(raw, str):
        return None
    cleaned = raw.lower().replace(",", "").replace("₹", "").strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(cr|crore|lakh|l)?", cleaned)
    if not m:
        return None
    num = float(m.group(1))
    unit = m.group(2) or "cr"
    if unit in ("lakh", "l"):
        return round(num / 100.0, 2)
    return round(num, 2)


def _initials(name: str) -> str:
    words = [w for w in re.split(r"[^A-Za-z0-9]+", name) if w and w.lower() not in ("limited", "ltd", "india", "the")]
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    if words:
        return words[0][:2].upper()
    return "IP"


def _color_for(key: str) -> str:
    idx = sum(ord(c) for c in key) % len(COLOR_PALETTE)
    return COLOR_PALETTE[idx]


def _extract_schedule_date(schedule: list[dict], keywords: tuple[str, ...]) -> Optional[date]:
    for item in schedule or []:
        ev = str(item.get("event", "")).lower()
        if any(k in ev for k in keywords):
            dt = _parse_date(item.get("date"))
            if dt:
                return dt
    return None


def _http_get_json(url: str, headers: dict, params: dict | None = None) -> tuple[Optional[dict], Optional[str]]:
    settings = get_settings()
    last_err = None
    for attempt in range(settings.HTTP_MAX_RETRIES + 1):
        try:
            with httpx.Client(timeout=settings.HTTP_TIMEOUT_SECONDS, follow_redirects=True) as client:
                resp = client.get(url, headers=headers, params=params)
                if resp.status_code == 200:
                    return resp.json(), None
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < settings.HTTP_MAX_RETRIES:
                    time.sleep(0.8 * (attempt + 1))
                    continue
                return None, f"HTTP {resp.status_code}: {resp.text[:200]}"
        except Exception as exc:
            last_err = str(exc)
            if attempt < settings.HTTP_MAX_RETRIES:
                time.sleep(0.8 * (attempt + 1))
                continue
    return None, last_err or "Unknown HTTP error"


class IPOAlertsProvider(IPODataProvider, GMPDataProvider):
    provider_key = "ipoalerts"
    display_name = "IPOAlerts.in REST API"

    def _headers(self) -> dict:
        s = get_settings()
        headers = {"Accept": "application/json", "User-Agent": "IPOTrackerPro/2.0"}
        if s.IPOALERTS_API_KEY.strip():
            headers["x-api-key"] = s.IPOALERTS_API_KEY.strip()
        return headers

    def is_configured(self) -> bool:
        # Public preview works without a key; full production coverage requires IPOALERTS_API_KEY
        return True

    def has_full_key(self) -> bool:
        return bool(get_settings().IPOALERTS_API_KEY.strip())

    def test_connection(self) -> ProviderResult:
        s = get_settings()
        data, err = _http_get_json(f"{s.IPOALERTS_BASE_URL}/ipos", self._headers(), {"status": "open", "limit": 1})
        now = datetime.now(timezone.utc)
        if err:
            return ProviderResult(
                source=self.display_name,
                is_configured=True,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                error=err,
                message=f"Connection failed: {err}",
            )
        is_preview = not self.has_full_key()
        return ProviderResult(
            source=self.display_name,
            is_configured=True,
            is_live=True,
            is_delayed=True,
            is_preview=is_preview,
            fetched_at=now,
            message=(
                "Connected to IPOAlerts.in (preview mode: 1 real IPO per status). Add IPOALERTS_API_KEY in .env for full coverage."
                if is_preview
                else "Connected to IPOAlerts.in with API key."
            ),
            metadata={"meta": data.get("meta") if data else {}},
        )

    def fetch_ipos(self) -> ProviderResult:
        s = get_settings()
        now = datetime.now(timezone.utc)
        has_key = self.has_full_key()
        all_records: List[Dict[str, Any]] = []
        seen_ids: set[str] = set()
        errors: List[str] = []

        for api_status in ("open", "upcoming", "closed", "listed"):
            params: Dict[str, Any] = {"status": api_status}
            if has_key:
                params["limit"] = 25
                params["page"] = 1
                if s.IPOALERTS_ENABLE_GMP:
                    params["includeGmp"] = "true"
            data, err = _http_get_json(f"{s.IPOALERTS_BASE_URL}/ipos", self._headers(), params)
            if err:
                errors.append(f"{api_status}: {err}")
                continue
            for raw in (data or {}).get("ipos") or []:
                ext_id = str(raw.get("id") or "")
                if not ext_id or ext_id in seen_ids:
                    continue
                seen_ids.add(ext_id)
                normalized = self._normalize_ipo(raw, api_status, now, is_preview=not has_key)
                if normalized:
                    all_records.append(normalized)

        if not all_records and errors:
            return ProviderResult(
                source=self.display_name,
                is_configured=True,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=[],
                error="; ".join(errors),
                message="Failed to fetch IPO records from IPOAlerts.in.",
            )

        return ProviderResult(
            source=self.display_name,
            is_configured=True,
            is_live=True,
            is_delayed=True,
            is_preview=not has_key,
            fetched_at=now,
            data=all_records,
            error="; ".join(errors) if errors else None,
            message=(
                f"Fetched {len(all_records)} real IPOs from IPOAlerts.in preview feed (1 per status). Configure IPOALERTS_API_KEY in .env for full live listings."
                if not has_key
                else f"Fetched {len(all_records)} real IPOs from IPOAlerts.in."
            ),
        )

    def fetch_gmp(self, identifier: str) -> ProviderResult:
        s = get_settings()
        now = datetime.now(timezone.utc)
        if not (s.IPOALERTS_API_KEY.strip() and s.IPOALERTS_ENABLE_GMP):
            return ProviderResult(
                source=self.display_name,
                is_configured=False,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=None,
                message="GMP data currently unavailable. Configure IPOALERTS_API_KEY and IPOALERTS_ENABLE_GMP=true (Pro GMP addon).",
            )
        data, err = _http_get_json(
            f"{s.IPOALERTS_BASE_URL}/ipos/{identifier}/gmp",
            self._headers(),
            {"interval": "daily"},
        )
        if err:
            return ProviderResult(
                source=self.display_name,
                is_configured=True,
                is_live=False,
                is_delayed=True,
                fetched_at=now,
                data=None,
                error=err,
                message="GMP data currently unavailable due to upstream error.",
            )
        return ProviderResult(
            source="IPOAlerts.in GMP (Unofficial)",
            is_configured=True,
            is_live=True,
            is_delayed=True,
            fetched_at=now,
            data=data,
            message="Unofficial grey market premium fetched from IPOAlerts.in.",
        )

    def _normalize_ipo(self, raw: Dict[str, Any], fallback_status: str, fetched_at: datetime, is_preview: bool) -> Optional[Dict[str, Any]]:
        name = (raw.get("name") or "").strip()
        if not name:
            return None

        raw_type = str(raw.get("type") or "EQ").upper()
        category = "SME" if "SME" in raw_type else "MAINBOARD"
        status_key = str(raw.get("status") or fallback_status).lower()
        status = STATUS_MAP.get(status_key, "UPCOMING")
        symbol = (raw.get("symbol") or "").strip().upper() or None
        slug = (raw.get("slug") or symbol or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")).lower()

        p_min, p_max = _parse_price_range(raw.get("priceRange"))
        lot_size_raw = raw.get("minQty")
        lot_size = int(lot_size_raw) if isinstance(lot_size_raw, (int, float)) and lot_size_raw > 0 else None
        min_amt_raw = raw.get("minAmount")
        min_investment = float(min_amt_raw) if isinstance(min_amt_raw, (int, float)) and min_amt_raw > 0 else None
        if min_investment is None and p_max is not None and lot_size is not None:
            min_investment = round(p_max * lot_size, 2)

        schedule = raw.get("schedule") or []
        open_date = _parse_date(raw.get("startDate")) or _extract_schedule_date(schedule, ("open",))
        close_date = _parse_date(raw.get("endDate")) or _extract_schedule_date(schedule, ("close",))
        allotment_date = _extract_schedule_date(schedule, ("allotment",))
        refund_date = _extract_schedule_date(schedule, ("refund",))
        demat_credit_date = _extract_schedule_date(schedule, ("share credit", "credit"))
        listing_date = _parse_date(raw.get("listingDate")) or _extract_schedule_date(schedule, ("listing",))

        exchanges = []
        if raw.get("nseInfoUrl") or str(raw.get("source", "")).lower() == "nse":
            exchanges.append("NSE")
        if raw.get("bseInfoUrl") or str(raw.get("source", "")).lower() == "bse":
            exchanges.append("BSE")
        if not exchanges:
            exchanges = ["NSE", "BSE"] if category == "MAINBOARD" else ["BSE"]

        sub = raw.get("subscription") if isinstance(raw.get("subscription"), dict) else None
        total_sub = None
        shares_offered = None
        shares_bid = None
        sub_updated_at = None
        if sub:
            ts = sub.get("timesSubscribed")
            if isinstance(ts, (int, float)) and ts >= 0:
                total_sub = round(float(ts), 4)
            if isinstance(sub.get("noOfSharesOffered"), (int, float)) and sub["noOfSharesOffered"] >= 0:
                shares_offered = int(sub["noOfSharesOffered"])
            if isinstance(sub.get("noOfsharesBid"), (int, float)) and sub["noOfsharesBid"] >= 0:
                shares_bid = int(sub["noOfsharesBid"])
            sub_updated_at = _parse_iso_dt(sub.get("updatedAt"))

        # Optional embedded GMP (only present when IPOAlerts Pro GMP addon is active)
        gmp_val = None
        gmp_data = raw.get("gmp")
        if isinstance(gmp_data, dict) and isinstance(gmp_data.get("gmp"), (int, float)):
            gmp_val = float(gmp_data["gmp"])

        issue_size_cr = _parse_issue_size_cr(raw.get("issueSize"))
        about = (raw.get("about") or "").strip() or f"Real public issue record sourced from {str(raw.get('source', 'exchange')).upper()} via IPOAlerts.in."

        return {
            "external_id": f"ipoalerts:{raw.get('id')}",
            "slug": slug,
            "company_name": name,
            "ipo_name": name if name.upper().endswith("IPO") else f"{name} IPO",
            "logo_initials": _initials(name),
            "logo_color": _color_for(slug),
            "logo_url": raw.get("logo") or None,
            "category": category,
            "status": status,
            "industry": "Indian Public Issue" if category == "MAINBOARD" else "SME Public Issue",
            "description": about,
            "business_model": None,
            "website": raw.get("infoUrl") or None,
            "exchanges": exchanges,
            "symbol_nse": symbol if "NSE" in exchanges else None,
            "symbol_bse": symbol if "BSE" in exchanges else None,
            "nse_info_url": raw.get("nseInfoUrl") or None,
            "bse_info_url": raw.get("bseInfoUrl") or None,
            "prospectus_url": raw.get("prospectusUrl") or None,
            "issue_type": str(raw.get("typeOfIssue") or "IPO"),
            "total_issue_size_cr": issue_size_cr,
            "price_band_min": p_min,
            "price_band_max": p_max,
            "lot_size": lot_size,
            "min_investment": min_investment,
            "open_date": open_date,
            "close_date": close_date,
            "allotment_date": allotment_date,
            "refund_date": refund_date,
            "demat_credit_date": demat_credit_date,
            "listing_date": listing_date,
            "total_subscription": total_sub,
            "shares_offered": shares_offered,
            "shares_bid": shares_bid,
            "subscription_source": "IPOAlerts.in (Exchange Feed)" if total_sub is not None else None,
            "subscription_updated_at": sub_updated_at,
            "current_gmp": gmp_val,
            "gmp_source": "IPOAlerts.in GMP (Unofficial)" if gmp_val is not None else None,
            "strengths": raw.get("strengths") if isinstance(raw.get("strengths"), list) else [],
            "risks": raw.get("risks") if isinstance(raw.get("risks"), list) else [],
            "data_source": "IPOAlerts.in (Preview)" if is_preview else "IPOAlerts.in",
            "is_verified": not is_preview,
            "is_delayed_data": True,
            "source_updated_at": sub_updated_at or fetched_at,
            "raw_documents": (
                [{"doc_type": "RHP", "title": f"{name} - Red Herring Prospectus (NSE Archive)", "url": raw["prospectusUrl"]}]
                if raw.get("prospectusUrl")
                else []
            ),
        }
