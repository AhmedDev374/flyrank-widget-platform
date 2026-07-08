from app.services.geo import (
    GeoEnrichmentService,
    GeoProviderError,
    MockGeoProviderOne,
    MockGeoProviderThree,
    MockGeoProviderTwo,
)


class AlwaysFailsProvider:
    name = "provider_1"

    def lookup(self, ip_address: str) -> dict:
        raise GeoProviderError("provider_1: simulated outage")


def test_provider_one_succeeds_when_healthy():
    service = GeoEnrichmentService(providers=[MockGeoProviderOne(), MockGeoProviderTwo(), MockGeoProviderThree()])
    result = service.enrich("8.8.8.8")
    assert result["provider"] == "provider_1"
    assert result["fallback_chain"] == []


def test_provider_one_failure_falls_back_to_provider_two():
    service = GeoEnrichmentService(
        providers=[AlwaysFailsProvider(), MockGeoProviderTwo(), MockGeoProviderThree()]
    )
    result = service.enrich("8.8.8.8")
    assert result["provider"] == "provider_2"
    assert len(result["fallback_chain"]) == 1
    assert result["fallback_chain"][0]["provider"] == "provider_1"


def test_full_fallback_chain_to_provider_three():
    class AlwaysFailsTwo:
        name = "provider_2"

        def lookup(self, ip_address: str) -> dict:
            raise GeoProviderError("provider_2: simulated outage")

    service = GeoEnrichmentService(
        providers=[AlwaysFailsProvider(), AlwaysFailsTwo(), MockGeoProviderThree()]
    )
    result = service.enrich("8.8.8.8")
    assert result["provider"] == "provider_3"
    assert len(result["fallback_chain"]) == 2


def test_provider_one_disabled_via_settings(monkeypatch):
    monkeypatch.setenv("GEO_PROVIDER_1_ENABLED", "false")
    from app.config import get_settings

    get_settings.cache_clear()
    try:
        service = GeoEnrichmentService()
        assert all(p.name != "provider_1" for p in service.providers)
        result = service.enrich("8.8.8.8")
        assert result["provider"] == "provider_2"
    finally:
        get_settings.cache_clear()


def test_all_providers_disabled_returns_safe_default():
    service = GeoEnrichmentService(providers=[])
    result = service.enrich("8.8.8.8")
    assert result["provider"] == "none"
    assert result["country"] == "Unknown"


def test_submission_uses_geo_fallback_end_to_end(client, created_widget):
    resp = client.post(
        "/submissions",
        json={"widget_id": created_widget["id"], "data": {"email": "geo-test@example.com"}},
    )
    assert resp.status_code == 201
