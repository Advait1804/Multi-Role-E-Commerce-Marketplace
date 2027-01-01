"""Integration tests for standard error response envelope."""


def test_404_error_envelope(client):
    """Verify non-existent route returns standard error format."""
    response = client.get("/api/v1/non_existent_route")
    assert response.status_code == 404
    payload = response.get_json()
    assert payload["success"] is False
    assert "error" in payload
    assert payload["error"]["code"] == "not_found"
    assert "message" in payload["error"]


def test_custom_app_exception_envelope(client):
    """Verify custom business exception returns appropriate error code and status."""
    response = client.get("/api/v1/test_price_changed_error")
    assert response.status_code == 409
    payload = response.get_json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "price_changed"
    assert payload["error"]["details"]["new_price"] == 2500
