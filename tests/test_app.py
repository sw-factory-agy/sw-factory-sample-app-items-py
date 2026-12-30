from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from items.main import app, service
from items.service import ItemNotFoundError, ItemService


@pytest.fixture(autouse=True)
def reset_store() -> None:
    service.clear()


def test_service_crud_and_validation() -> None:
    store = ItemService()
    created = store.create_item("Write spec", description="Draft M1", status="todo")
    assert created.id == 1
    assert created.title == "Write spec"
    assert created.status == "todo"

    store.create_item("Build API", status="in_progress")
    assert len(store.list_items()) == 2
    assert [i.id for i in store.list_items(status="in_progress")] == [2]

    updated = store.update_item(1, status="done", title="Final spec")
    assert updated.status == "done"
    assert updated.title == "Final spec"

    with pytest.raises(ValueError):
        store.create_item("   ")
    with pytest.raises(ValueError):
        store.create_item("Bad status", status="blocked")
    with pytest.raises(ValueError):
        store.update_item(1, title="  ")
    with pytest.raises(ItemNotFoundError):
        store.update_item(999, status="done")


def test_api_health_and_items_lifecycle() -> None:
    client = TestClient(app)

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json() == {"status": "ok"}

    assert client.get("/items").json() == []

    create_resp = client.post(
        "/items",
        json={"title": "Add pagination", "description": "Workshop issue", "status": "todo"},
    )
    assert create_resp.status_code == 201
    item = create_resp.json()
    assert item["id"] == 1
    assert item["title"] == "Add pagination"
    assert item["status"] == "todo"

    client.post("/items", json={"title": "Ship release", "status": "done"})
    filtered = client.get("/items", params={"status": "done"})
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["title"] == "Ship release"

    patch_resp = client.patch("/items/1", json={"status": "in_progress", "title": "Add cursor pagination"})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "in_progress"
    assert patch_resp.json()["title"] == "Add cursor pagination"


def test_api_error_responses() -> None:
    client = TestClient(app)

    missing = client.patch("/items/404", json={"status": "done"})
    assert missing.status_code == 404

    blank_title = client.post("/items", json={"title": "   "})
    assert blank_title.status_code == 422

    bad_status = client.post("/items", json={"title": "Valid", "status": "invalid"})
    assert bad_status.status_code == 422


def test_service_search_items_by_title() -> None:
    store = ItemService()
    store.create_item("Recommended reading", status="todo")
    store.create_item("Python tutorials", status="in_progress")
    store.create_item("Reading list", status="done")

    assert [i.title for i in store.list_items(title="reco")] == ["Recommended reading"]
    assert [i.title for i in store.list_items(title="RECOMMENDED")] == ["Recommended reading"]
    assert [i.title for i in store.list_items(title="read")] == ["Recommended reading", "Reading list"]
    assert store.list_items(title="nonexistent") == []
    assert len(store.list_items(title=None)) == 3
    assert len(store.list_items(title="")) == 3
    assert len(store.list_items(title="   ")) == 3
    assert [i.title for i in store.list_items(status="done", title="read")] == ["Reading list"]


def test_api_search_items_by_title_partial_case_insensitive() -> None:
    client = TestClient(app)
    client.post("/items", json={"title": "Recommended reading", "status": "todo"})
    client.post("/items", json={"title": "Python tutorials", "status": "todo"})

    for query in ("reco", "read", "READ", "RECOMMENDED", "  reco  "):
        resp = client.get("/items", params={"title": query})
        assert resp.status_code == 200
        titles = [item["title"] for item in resp.json()]
        assert titles == ["Recommended reading"]


def test_api_search_items_by_title_multiple_matches() -> None:
    client = TestClient(app)
    client.post("/items", json={"title": "Read book", "status": "todo"})
    client.post("/items", json={"title": "Reading list", "status": "done"})
    client.post("/items", json={"title": "Python book", "status": "todo"})

    resp = client.get("/items", params={"title": "read"})
    assert resp.status_code == 200
    titles = [item["title"] for item in resp.json()]
    assert titles == ["Read book", "Reading list"]

    combined_resp = client.get("/items", params={"title": "read", "status": "done"})
    assert combined_resp.status_code == 200
    assert [item["title"] for item in combined_resp.json()] == ["Reading list"]


def test_api_search_items_by_title_no_matches() -> None:
    client = TestClient(app)
    client.post("/items", json={"title": "Recommended reading", "status": "todo"})

    resp = client.get("/items", params={"title": "nonexistent"})
    assert resp.status_code == 200
    assert resp.json() == []


def test_api_list_items_without_title_filter() -> None:
    client = TestClient(app)
    client.post("/items", json={"title": "Recommended reading", "status": "todo"})
    client.post("/items", json={"title": "Python tutorials", "status": "done"})

    resp = client.get("/items")
    assert resp.status_code == 200
    assert [item["title"] for item in resp.json()] == ["Recommended reading", "Python tutorials"]

    empty_resp = client.get("/items", params={"title": ""})
    assert empty_resp.status_code == 200
    assert [item["title"] for item in empty_resp.json()] == ["Recommended reading", "Python tutorials"]
