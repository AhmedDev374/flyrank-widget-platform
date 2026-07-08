"""
IP -> Geo enrichment with a fallback chain of mock providers.

Provider 1 -> Provider 2 -> Provider 3

Each provider can fail (raise GeoProviderError) or be disabled via settings,
in which case the chain moves on to the next provider. If all providers
fail, a safe "unknown" geo payload is returned instead of raising -- geo
enrichment must never block a submission.
"""
from abc import ABC, abstractmethod
from typing import Optional

from app.config import get_settings


class GeoProviderError(Exception):
    """Raised by a provider when it cannot resolve the IP."""


class BaseGeoProvider(ABC):
    name: str = "base"

    @abstractmethod
    def lookup(self, ip_address: str) -> dict:
        ...


class MockGeoProviderOne(BaseGeoProvider):
    """Primary provider. Simulates a fast, usually-reliable geo API."""

    name = "provider_1"

    def lookup(self, ip_address: str) -> dict:
        if ip_address in ("", "unknown", None):
            raise GeoProviderError("provider_1: invalid ip")
        return {
            "provider": self.name,
            "ip": ip_address,
            "country": "United States",
            "country_code": "US",
            "region": "California",
            "city": "San Francisco",
        }


class MockGeoProviderTwo(BaseGeoProvider):
    """Secondary provider used when provider 1 is unavailable/disabled."""

    name = "provider_2"

    def lookup(self, ip_address: str) -> dict:
        if ip_address in ("", "unknown", None):
            raise GeoProviderError("provider_2: invalid ip")
        return {
            "provider": self.name,
            "ip": ip_address,
            "country": "United States",
            "country_code": "US",
            "region": "Unknown",
            "city": "Unknown",
        }


class MockGeoProviderThree(BaseGeoProvider):
    """Last-resort provider. Always succeeds with a coarse, generic result."""

    name = "provider_3"

    def lookup(self, ip_address: str) -> dict:
        return {
            "provider": self.name,
            "ip": ip_address or "unknown",
            "country": "Unknown",
            "country_code": "XX",
            "region": "Unknown",
            "city": "Unknown",
        }


class GeoEnrichmentService:
    """Runs the fallback chain: provider 1 -> provider 2 -> provider 3."""

    def __init__(self, providers: Optional[list[BaseGeoProvider]] = None):
        settings = get_settings()
        if providers is not None:
            self.providers = providers
        else:
            self.providers = []
            if settings.GEO_PROVIDER_1_ENABLED:
                self.providers.append(MockGeoProviderOne())
            if settings.GEO_PROVIDER_2_ENABLED:
                self.providers.append(MockGeoProviderTwo())
            if settings.GEO_PROVIDER_3_ENABLED:
                self.providers.append(MockGeoProviderThree())

    def enrich(self, ip_address: Optional[str]) -> dict:
        errors = []
        for provider in self.providers:
            try:
                result = provider.lookup(ip_address or "")
                result["fallback_chain"] = errors
                return result
            except GeoProviderError as exc:
                errors.append({"provider": provider.name, "error": str(exc)})
                continue
        # All providers disabled or failed -- return a safe default.
        return {
            "provider": "none",
            "ip": ip_address or "unknown",
            "country": "Unknown",
            "country_code": "XX",
            "region": "Unknown",
            "city": "Unknown",
            "fallback_chain": errors,
        }
