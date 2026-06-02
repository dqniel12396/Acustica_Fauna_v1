from app.core.config import settings


def test_full_health_responds_when_ml_is_down(client, monkeypatch):
    monkeypatch.setattr(settings, "ML_API_BASE_URL", "http://127.0.0.1:9")

    response = client.get("/api/health/full")

    assert response.status_code == 200
    payload = response.json()
    assert payload["backend_status"] == "up"
    assert payload["ml_status"] == "down"
    assert payload["ml_api_base_url"] == "http://127.0.0.1:9"
    assert "allowed_audio_roots" in payload
    assert "storage_status" in payload


def test_full_health_handles_empty_ml_api_base_url(client, monkeypatch):
    monkeypatch.setattr(settings, "ML_API_BASE_URL", "")

    response = client.get("/api/health/full")

    assert response.status_code == 200
    payload = response.json()
    assert payload["backend_status"] == "up"
    assert payload["ml_status"] == "down"
    assert payload["ml_api_base_url"] == ""
