from ha_workbench.catalog import get_catalog
from ha_workbench.widgets import widget_manifest


def test_catalog_has_read_and_write_examples(client):
    response = client.get("/api/catalog")
    assert response.status_code == 200
    catalog = response.get_json()
    assert any(item["path"] == "/api/states" for item in catalog["rest"])
    assert any(item["risk"] == "write" for item in catalog["rest"])
    assert any(item["type"] == "call_service" for item in catalog["websocket"])


def test_catalog_ids_are_unique():
    catalog = get_catalog()
    ids = [item["id"] for group in [catalog["rest"], catalog["websocket"]] for item in group]
    assert len(ids) == len(set(ids))


def test_widget_manifest_is_loadable():
    manifest = widget_manifest()
    ids = {widget["id"] for widget in manifest["widgets"]}
    assert {"connection", "states", "events", "action", "chart", "template", "request"} <= ids
    assert all(item["widget"] in ids for item in manifest["default_layout"])

