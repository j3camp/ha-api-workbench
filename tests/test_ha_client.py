import json

import httpx
import pytest

from ha_workbench.ha_client import HomeAssistantRestClient, normalize_base_url, websocket_url


def test_normalize_base_url_and_websocket_url():
    assert normalize_base_url("https://ha.example.test/") == "https://ha.example.test"
    assert websocket_url("https://ha.example.test") == "wss://ha.example.test/api/websocket"
    assert websocket_url("http://ha.local:8123/base/") == "ws://ha.local:8123/base/api/websocket"


@pytest.mark.parametrize("value", ["", "ha.local:8123", "ftp://ha.local", "http://user:pass@ha.local"])
def test_rejects_unsafe_base_urls(value):
    with pytest.raises(ValueError):
        normalize_base_url(value)


def test_rest_client_adds_auth_and_parses_json():
    def handler(request):
        assert request.headers["Authorization"] == "Bearer secret"
        return httpx.Response(200, json={"message": "API running."})

    client = HomeAssistantRestClient(
        "http://ha.local:8123", "secret", transport=httpx.MockTransport(handler)
    )
    result = client.request("GET", "/api/")
    client.close()
    assert result["ok"] is True
    assert result["body"] == {"message": "API running."}


def test_rest_client_restricts_paths():
    client = HomeAssistantRestClient(
        "http://ha.local:8123",
        "secret",
        transport=httpx.MockTransport(lambda request: httpx.Response(200, content=json.dumps({}))),
    )
    with pytest.raises(ValueError):
        client.request("GET", "https://attacker.example/data")
    client.close()

