import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_health_endpoint(client):
    response = client.get(reverse("health-check"))
    assert response.status_code == 200
    assert "X-Request-ID" in response
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"]["status"] == "healthy"


@pytest.mark.django_db
def test_openapi_schema_endpoint(client):
    response = client.get(reverse("schema"))
    assert response.status_code == 200
