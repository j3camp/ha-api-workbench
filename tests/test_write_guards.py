import pytest


@pytest.mark.parametrize("confirmation", [None, False, "true", 1])
def test_given_rest_write_when_confirmation_is_not_literal_true_then_request_is_rejected(
    api_harness, confirmation
):
    response = api_harness.client.post(
        "/api/ha/rest",
        json={
            "method": "POST",
            "path": "/api/template",
            "body": {},
            "confirm": confirmation,
        },
    )
    assert response.status_code == 400
    assert "confirm=true" in response.get_json()["error"]
    assert api_harness.connection.rest.calls == []


@pytest.mark.parametrize("command_type", ["call_service", "fire_event"])
@pytest.mark.parametrize("confirmation", [None, False, "true", 1])
def test_given_state_changing_command_when_not_confirmed_then_command_is_rejected(
    api_harness, command_type, confirmation
):
    response = api_harness.client.post(
        "/api/ha/ws",
        json={"command": {"type": command_type}, "confirm": confirmation},
    )
    assert response.status_code == 400
    assert api_harness.connection.ws.commands == []


def test_given_read_command_when_not_confirmed_then_command_is_allowed(api_harness):
    response = api_harness.client.post(
        "/api/ha/ws", json={"command": {"type": "get_states"}}
    )
    assert response.status_code == 200
    assert response.get_json()["ok"] is True


def test_given_rest_write_when_confirmation_is_literal_true_then_request_is_allowed(api_harness):
    response = api_harness.client.post(
        "/api/ha/rest",
        json={"method": "DELETE", "path": "/api/states/light.example", "confirm": True},
    )
    assert response.status_code == 200
    assert api_harness.connection.rest.calls[0]["method"] == "DELETE"


def test_given_state_changing_command_when_confirmation_is_true_then_command_is_allowed(
    api_harness,
):
    command = {"type": "call_service", "domain": "light", "service": "turn_on"}

    response = api_harness.client.post(
        "/api/ha/ws", json={"command": command, "confirm": True}
    )

    assert response.status_code == 200
    assert api_harness.connection.ws.commands == [command]
