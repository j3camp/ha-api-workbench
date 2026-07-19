import httpx
import pytest

from ha_workbench.ha_client import HomeAssistantError


def assert_api_error(response, status, message):
    assert response.status_code == status
    assert response.get_json() == {"ok": False, "error": message}


@pytest.mark.parametrize("payload", [["not", "an", "object"], "text", 42])
def test_given_non_object_json_when_api_called_then_returns_validation_error(api_harness, payload):
    response = api_harness.client.post("/api/ha/rest", json=payload)
    assert_api_error(response, 400, "JSON request body must be an object")


def test_given_invalid_rest_input_when_client_rejects_it_then_returns_400(api_harness):
    api_harness.connection.rest.error = ValueError("Only Home Assistant /api paths are allowed")

    response = api_harness.client.post(
        "/api/ha/rest", json={"method": "GET", "path": "https://attacker.example/data"}
    )

    assert_api_error(response, 400, "Only Home Assistant /api paths are allowed")


@pytest.mark.parametrize(
    "error",
    [HomeAssistantError("Home Assistant unavailable"), httpx.ConnectError("Connection failed")],
)
def test_given_upstream_failure_when_rest_called_then_returns_502(api_harness, error):
    api_harness.connection.rest.error = error

    response = api_harness.client.post(
        "/api/ha/rest", json={"method": "GET", "path": "/api/states"}
    )

    assert_api_error(response, 502, str(error))


def test_given_unsuccessful_rest_response_when_returned_then_preserves_wrapper(api_harness):
    api_harness.connection.rest.result = {
        "ok": False,
        "status": 404,
        "content_type": "application/json",
        "headers": {},
        "body": {"message": "Not found"},
    }

    response = api_harness.client.post(
        "/api/ha/rest", json={"method": "GET", "path": "/api/states/missing"}
    )

    assert response.status_code == 502
    assert response.get_json()["status"] == 404


def test_given_invalid_websocket_payload_when_called_then_returns_400(api_harness):
    response = api_harness.client.post("/api/ha/ws", json={"command": "get_states"})

    assert_api_error(response, 400, "WebSocket command must be an object")


def test_given_websocket_failure_when_command_called_then_returns_502(api_harness):
    api_harness.connection.ws.error = HomeAssistantError("Command timed out")

    response = api_harness.client.post(
        "/api/ha/ws", json={"command": {"type": "get_states"}}
    )

    assert_api_error(response, 502, "Command timed out")


def test_given_connected_session_when_status_requested_then_returns_public_status(api_harness):
    response = api_harness.client.get("/api/session/status")

    assert response.status_code == 200
    assert response.get_json() == {
        "ok": True,
        "connected": True,
        "base_url": "https://ha.example.test",
        "ha_version": "2026.7.0",
    }


def test_given_connected_session_when_disconnected_then_connection_is_closed(api_harness):
    response = api_harness.client.post("/api/session/disconnect")

    assert response.get_json() == {"ok": True, "connected": False}
    assert api_harness.connection.closed is True
    assert api_harness.manager.disconnect_calls == [api_harness.client_id]


def test_given_connection_details_when_connect_succeeds_then_token_is_not_returned(api_harness):
    response = api_harness.client.post(
        "/api/session/connect",
        json={"base_url": "https://ha.example.test", "token": "fake-token", "verify_ssl": False},
    )

    assert response.status_code == 200
    assert "token" not in response.get_json()
    assert api_harness.manager.connect_calls == [
        {
            "client_id": api_harness.client_id,
            "base_url": "https://ha.example.test",
            "token": "fake-token",
            "verify_ssl": False,
        }
    ]


def test_given_invalid_connection_details_when_connect_called_then_returns_400(api_harness):
    api_harness.manager.connect_error = ValueError("A Home Assistant access token is required")

    response = api_harness.client.post(
        "/api/session/connect", json={"base_url": "https://ha.example.test"}
    )

    assert_api_error(response, 400, "A Home Assistant access token is required")


def test_given_connection_transport_failure_when_connect_called_then_returns_502(api_harness):
    api_harness.manager.connect_error = OSError("Network unavailable")

    response = api_harness.client.post(
        "/api/session/connect",
        json={"base_url": "https://ha.example.test", "token": "fake-token"},
    )

    assert_api_error(response, 502, "Network unavailable")


def test_given_event_type_when_subscribed_then_trimmed_value_is_forwarded(api_harness):
    response = api_harness.client.post(
        "/api/ha/events/subscribe", json={"event_type": "  state_changed  "}
    )

    assert response.status_code == 200
    assert response.get_json()["event_type"] == "state_changed"
    assert api_harness.connection.ws.subscriptions == ["state_changed"]


def test_given_states_result_when_requested_then_returns_state_list(api_harness):
    states = [{"entity_id": "light.example", "state": "on"}]
    api_harness.connection.ws.command_result = {
        "type": "result",
        "success": True,
        "result": states,
    }

    response = api_harness.client.get("/api/ha/states")

    assert response.get_json() == {"ok": True, "states": states}
    assert api_harness.connection.ws.commands == [{"type": "get_states"}]
