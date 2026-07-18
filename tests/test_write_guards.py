class FakeRest:
    def request(self, method, path, json_body=None, params=None):
        return {"ok": True, "status": 200, "body": {"method": method, "path": path}}


class FakeWS:
    def command(self, command):
        return {"type": "result", "success": True, "result": command}


class FakeConnection:
    def __init__(self):
        self.rest = FakeRest()
        self.ws = FakeWS()

    def close(self):
        return None


def install_fake_connection(client, app):
    with client.session_transaction() as session:
        session["workbench_client_id"] = "test-client"
    app.extensions["ha_connections"]._connections["test-client"] = FakeConnection()


def test_rest_write_requires_confirmation(client, app):
    install_fake_connection(client, app)
    response = client.post(
        "/api/ha/rest", json={"method": "POST", "path": "/api/template", "body": {}}
    )
    assert response.status_code == 400
    assert "confirm=true" in response.get_json()["error"]


def test_ws_action_requires_confirmation(client, app):
    install_fake_connection(client, app)
    response = client.post(
        "/api/ha/ws",
        json={"command": {"type": "call_service", "domain": "light", "service": "turn_on"}},
    )
    assert response.status_code == 400


def test_read_commands_do_not_require_confirmation(client, app):
    install_fake_connection(client, app)
    response = client.post("/api/ha/ws", json={"command": {"type": "get_states"}})
    assert response.status_code == 200
    assert response.get_json()["ok"] is True
