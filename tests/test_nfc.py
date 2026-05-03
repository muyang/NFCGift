import pytest


@pytest.mark.asyncio
async def test_resolve_nfc_not_found(client):
    res = await client.get("/api/nfc/nonexistent")
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_resolve_nfc_unbound(client, sample_nfc_tag):
    res = await client.get(f"/api/nfc/{sample_nfc_tag.id}")
    assert res.status_code == 200
    data = res.json()
    assert data["mode"] == "unbound"
    assert data["content"] is None


@pytest.mark.asyncio
async def test_bind_nfc_gift_mode(client, sample_nfc_tag, sample_content):
    res = await client.post(
        "/api/nfc/bind",
        json={
            "nfc_id": sample_nfc_tag.id,
            "mode": "gift",
            "content_id": str(sample_content.id),
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["nfc_id"] == sample_nfc_tag.id
    assert data["mode"] == "gift"

    # Resolve should now return content
    res2 = await client.get(f"/api/nfc/{sample_nfc_tag.id}")
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["mode"] == "gift"
    assert data2["content"]["title"] == "Test Video"


@pytest.mark.asyncio
async def test_bind_nfc_daily_mode(client, sample_nfc_tag, sample_content):
    res = await client.post(
        "/api/nfc/bind",
        json={
            "nfc_id": sample_nfc_tag.id,
            "mode": "daily",
            "content_id": str(sample_content.id),
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["mode"] == "daily"


@pytest.mark.asyncio
async def test_resolve_gift_returns_content(client, sample_nfc_tag, sample_content):
    await client.post(
        "/api/nfc/bind",
        json={
            "nfc_id": sample_nfc_tag.id,
            "mode": "gift",
            "content_id": str(sample_content.id),
        },
    )
    res = await client.get(f"/api/nfc/{sample_nfc_tag.id}")
    assert res.status_code == 200
    data = res.json()
    assert data["content"]["id"] == str(sample_content.id)
    assert data["content"]["type"] == "video"
