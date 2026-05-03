import pytest


@pytest.mark.asyncio
async def test_admin_stats(client):
    res = await client.get("/api/admin/stats")
    assert res.status_code == 200
    data = res.json()
    assert "total_users" in data
    assert "total_nfc_tags" in data
    assert "total_contents" in data


@pytest.mark.asyncio
async def test_create_and_list_products(client):
    # Create
    res = await client.post("/api/admin/products", json={
        "name": "NFC Love Tag",
        "sku": "NFC-LOVE-001",
        "price": 2999,
        "stock": 100,
        "description": "A romantic NFC tag pair"
    })
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "NFC Love Tag"
    assert data["price"] == 2999
    product_id = data["id"]

    # List
    list_res = await client.get("/api/admin/products")
    assert list_res.status_code == 200
    products = list_res.json()
    assert len(products) >= 1

    # Update
    update_res = await client.put(f"/api/admin/products/{product_id}", json={
        "stock": 50
    })
    assert update_res.status_code == 200
    assert update_res.json()["stock"] == 50

    # Delete
    del_res = await client.delete(f"/api/admin/products/{product_id}")
    assert del_res.status_code == 200


@pytest.mark.asyncio
async def test_create_and_list_templates(client):
    res = await client.post("/api/admin/templates", json={
        "name": "Birthday Card",
        "type": "card",
        "category": "birthday",
        "content_structure": "Happy Birthday {name}!"
    })
    assert res.status_code == 201
    data = res.json()
    assert data["name"] == "Birthday Card"

    list_res = await client.get("/api/admin/templates")
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # Delete
    del_res = await client.delete(f"/api/admin/templates/{data['id']}")
    assert del_res.status_code == 200


@pytest.mark.asyncio
async def test_list_users(client):
    res = await client.get("/api/admin/users")
    assert res.status_code == 200
    assert isinstance(res.json(), list)
