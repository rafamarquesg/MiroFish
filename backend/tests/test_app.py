"""App-level smoke tests."""


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"


def test_404_no_traceback(client):
    response = client.get("/this-route-does-not-exist")
    assert response.status_code == 404
    body = response.get_data(as_text=True)
    assert "Traceback" not in body
    assert "traceback" not in response.get_json().get("error", "").lower()


def test_cors_restricted(client):
    response = client.get(
        "/health",
        headers={"Origin": "https://evil.example.com"},
    )
    origin_header = response.headers.get("Access-Control-Allow-Origin", "")
    assert origin_header != "*"
    assert origin_header != "https://evil.example.com"
