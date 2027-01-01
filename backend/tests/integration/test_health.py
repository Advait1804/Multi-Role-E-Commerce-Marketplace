"""Integration test for health check endpoint."""


def test_health_check_endpoint(client):
    """Verify GET /api/v1/health returns 200 and standard success envelope."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["data"]["status"] == "healthy"
    assert data["data"]["database"] == "connected"
    assert "Service is operational" in data["message"]
