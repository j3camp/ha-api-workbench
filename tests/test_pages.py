def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.get_json()["service"] == "ha-api-workbench"


def test_pages_render(client):
    for path in ["/", "/catalog", "/playground"]:
        response = client.get(path)
        assert response.status_code == 200
        assert b"HA API" in response.data


def test_disconnected_api_is_explicit(client):
    response = client.get("/api/ha/states")
    assert response.status_code == 409
    assert "Connect" in response.get_json()["error"]

