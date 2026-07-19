from dataclasses import dataclass, field

import pytest

from ha_workbench import create_app


class RecordingRestClient:
    def __init__(self):
        self.calls = []
        self.error = None
        self.result = {
            "ok": True,
            "status": 200,
            "content_type": "application/json",
            "headers": {},
            "body": {"message": "ok"},
        }

    def request(self, method, path, json_body=None, params=None):
        self.calls.append(
            {"method": method, "path": path, "json_body": json_body, "params": params}
        )
        if self.error:
            raise self.error
        return self.result


class RecordingWebSocketClient:
    def __init__(self):
        self.commands = []
        self.subscriptions = []
        self.error = None
        self.command_result = {"type": "result", "success": True, "result": []}
        self.subscription_result = {"type": "result", "success": True, "result": None}

    def command(self, command):
        self.commands.append(command)
        if self.error:
            raise self.error
        return self.command_result

    def subscribe_events(self, event_type):
        self.subscriptions.append(event_type)
        if self.error:
            raise self.error
        return self.subscription_result


class StubConnection:
    def __init__(self):
        self.rest = RecordingRestClient()
        self.ws = RecordingWebSocketClient()
        self.closed = False

    def status(self):
        return {
            "connected": True,
            "base_url": "https://ha.example.test",
            "ha_version": "2026.7.0",
        }

    def close(self):
        self.closed = True


class StubConnectionManager:
    def __init__(self, connection):
        self.connection = connection
        self.connect_calls = []
        self.disconnect_calls = []
        self.connect_error = None

    def get(self, client_id):
        return self.connection

    def connect(self, client_id, base_url, token, verify_ssl=True):
        self.connect_calls.append(
            {
                "client_id": client_id,
                "base_url": base_url,
                "token": token,
                "verify_ssl": verify_ssl,
            }
        )
        if self.connect_error:
            raise self.connect_error
        return self.connection

    def disconnect(self, client_id):
        self.disconnect_calls.append(client_id)
        if self.connection:
            self.connection.close()
        self.connection = None


@dataclass
class ApiHarness:
    client: object
    connection: StubConnection
    manager: StubConnectionManager
    client_id: str = field(default="test-client")


@pytest.fixture()
def app():
    return create_app({"TESTING": True, "SECRET_KEY": "test-secret"})


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def api_harness(client, app):
    connection = StubConnection()
    manager = StubConnectionManager(connection)
    app.extensions["ha_connections"] = manager
    with client.session_transaction() as session:
        session["workbench_client_id"] = "test-client"
    return ApiHarness(client=client, connection=connection, manager=manager)
