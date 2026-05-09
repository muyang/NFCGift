import pytest


@pytest.mark.asyncio
async def test_create_and_list_chips(client):
    # Create a chip
    res = await client.post("/api/admin/chips", json={
        "id": "chip_001",
        "uid": "04A1B2C3D4E5F6",
        "url": "https://example.com/nfc/chip_001",
        "batch_id": "BATCH-2024"
    })
    assert res.status_code == 201
    data = res.json()
    assert data["id"] == "chip_001"
    assert data["uid"] == "04A1B2C3D4E5F6"
    assert data["status"] == "in_stock"
    assert data["batch_id"] == "BATCH-2024"

    # List chips
    list_res = await client.get("/api/admin/chips")
    assert list_res.status_code == 200
    chips = list_res.json()
    assert len(chips) >= 1
    assert any(c["id"] == "chip_001" for c in chips)

    # Filter by status
    filter_res = await client.get("/api/admin/chips?status=in_stock")
    assert filter_res.status_code == 200
    for c in filter_res.json():
        assert c["status"] == "in_stock"

    # Filter by batch
    batch_res = await client.get("/api/admin/chips?batch_id=BATCH-2024")
    assert batch_res.status_code == 200
    for c in batch_res.json():
        assert c["batch_id"] == "BATCH-2024"


@pytest.mark.asyncio
async def test_update_chip(client):
    # Create a chip
    await client.post("/api/admin/chips", json={"id": "chip_002"})

    # Update chip
    res = await client.put("/api/admin/chips/chip_002", json={
        "url": "https://example.com/gift",
        "status": "activated"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["url"] == "https://example.com/gift"
    assert data["status"] == "activated"


@pytest.mark.asyncio
async def test_delete_chip(client):
    await client.post("/api/admin/chips", json={"id": "chip_003"})

    del_res = await client.delete("/api/admin/chips/chip_003")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    # Should be 404 for non-existent
    del_res2 = await client.delete("/api/admin/chips/chip_003")
    assert del_res2.status_code == 404


@pytest.mark.asyncio
async def test_batch_create_chips(client):
    res = await client.post("/api/admin/chips/batch", json={
        "id_prefix": "nfc_batch",
        "count": 10,
        "batch_id": "BULK-001"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["created"] == 10

    # Verify chips were created
    list_res = await client.get("/api/admin/chips?batch_id=BULK-001")
    assert list_res.status_code == 200
    chips = list_res.json()
    assert len(chips) == 10
    assert chips[0]["id"].startswith("nfc_batch")


@pytest.mark.asyncio
async def test_create_and_list_routes(client):
    # Create a route
    res = await client.post("/api/admin/routes", json={
        "name": "NFC Gift Redirect",
        "pattern": "/nfc/{nfc_id}",
        "target_template": "/static/nfc/index.html?id={nfc_id}",
        "description": "Redirect NFC scan to gift page"
    })
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "NFC Gift Redirect"
    assert data["pattern"] == "/nfc/{nfc_id}"
    assert data["is_active"] is True
    route_id = data["id"]

    # List routes
    list_res = await client.get("/api/admin/routes")
    assert list_res.status_code == 200
    routes = list_res.json()
    assert len(routes) >= 1
    assert any(r["id"] == route_id for r in routes)

    # Update route
    update_res = await client.put(f"/api/admin/routes/{route_id}", json={
        "is_active": False,
        "description": "Updated description"
    })
    assert update_res.status_code == 200
    assert update_res.json()["is_active"] is False
    assert update_res.json()["description"] == "Updated description"

    # Delete route
    del_res = await client.delete(f"/api/admin/routes/{route_id}")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    # Verify deleted
    del_res2 = await client.delete(f"/api/admin/routes/{route_id}")
    assert del_res2.status_code == 404


@pytest.mark.asyncio
async def test_admin_list_and_delete_pairs(client, db_session):
    from app.models import NFCTag, NFCPair

    # Create two tags and a pair
    tag_a = NFCTag(id="pair_tag_a", status="unbound")
    tag_b = NFCTag(id="pair_tag_b", status="unbound")
    db_session.add_all([tag_a, tag_b])
    await db_session.flush()

    pair = NFCPair(tag_a_id="pair_tag_a", tag_b_id="pair_tag_b")
    db_session.add(pair)
    await db_session.commit()

    # List pairs
    list_res = await client.get("/api/admin/pairs")
    assert list_res.status_code == 200
    pairs = list_res.json()
    assert len(pairs) >= 1
    found = [p for p in pairs if p["tag_a_id"] == "pair_tag_a"]
    assert len(found) == 1
    assert found[0]["message_count"] == 0

    # Delete pair
    pair_id = found[0]["id"]
    del_res = await client.delete(f"/api/admin/pairs/{pair_id}")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    # Should be 404 after deletion
    del_res2 = await client.delete(f"/api/admin/pairs/{pair_id}")
    assert del_res2.status_code == 404


@pytest.mark.asyncio
async def test_chip_update_not_found(client):
    res = await client.put("/api/admin/chips/nonexistent", json={"status": "sold"})
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_create_chip_missing_id(client):
    res = await client.post("/api/admin/chips", json={})
    assert res.status_code == 422
