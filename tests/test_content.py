import pytest


@pytest.mark.asyncio
async def test_create_content(client):
    res = await client.post(
        "/api/contents",
        json={
            "type": "video",
            "title": "Happy Birthday",
            "content_url": "http://localhost:8000/uploads/birthday.mp4",
            "category": "birthday",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Happy Birthday"
    assert data["type"] == "video"
    assert data["category"] == "birthday"


@pytest.mark.asyncio
async def test_list_contents(client, sample_content):
    res = await client.get("/api/contents")
    assert res.status_code == 200
    data = res.json()
    assert len(data) >= 1
    assert any(c["title"] == "Test Video" for c in data)


@pytest.mark.asyncio
async def test_get_content_by_id(client, sample_content):
    res = await client.get(f"/api/contents/{sample_content.id}")
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == "Test Video"


@pytest.mark.asyncio
async def test_get_content_not_found(client):
    res = await client.get("/api/contents/00000000-0000-0000-0000-000000000000")
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_list_contents_filter_type(client, sample_content):
    card_res = await client.post(
        "/api/contents",
        json={
            "type": "card",
            "title": "Love Card",
            "content_url": "http://test/card.jpg",
        },
    )
    assert card_res.status_code == 201

    res = await client.get("/api/contents?type=video")
    data = res.json()
    assert all(c["type"] == "video" for c in data)
