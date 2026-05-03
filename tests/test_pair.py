import pytest


@pytest.mark.asyncio
async def test_create_pair(client, sample_content):
    # First bind two NFC tags
    await client.post("/api/nfc/bind", json={
        "nfc_id": "tag_a_001", "mode": "gift", "content_id": str(sample_content.id)
    })
    await client.post("/api/nfc/bind", json={
        "nfc_id": "tag_b_001", "mode": "gift", "content_id": str(sample_content.id)
    })

    res = await client.post("/api/pair/create", json={
        "nfc_id_a": "tag_a_001",
        "nfc_id_b": "tag_b_001",
    })
    assert res.status_code == 201
    data = res.json()
    assert data["tag_a_id"] == "tag_a_001"
    assert data["tag_b_id"] == "tag_b_001"


@pytest.mark.asyncio
async def test_push_content_to_pair(client, sample_content):
    await client.post("/api/nfc/bind", json={
        "nfc_id": "tag_c_001", "mode": "gift", "content_id": str(sample_content.id)
    })
    await client.post("/api/nfc/bind", json={
        "nfc_id": "tag_d_001", "mode": "gift", "content_id": str(sample_content.id)
    })
    pair_res = await client.post("/api/pair/create", json={
        "nfc_id_a": "tag_c_001",
        "nfc_id_b": "tag_d_001",
    })
    pair_id = pair_res.json()["id"]

    # Create a new content to push
    content_res = await client.post("/api/contents", json={
        "type": "card", "title": "Love Message",
        "content_url": "I miss you", "category": "love"
    })
    content_id = content_res.json()["id"]

    # Push from user A to tag B
    push_res = await client.post(f"/api/pair/{pair_id}/push", json={
        "from_user_id": None,
        "to_nfc_id": "tag_d_001",
        "content_id": content_id,
    })
    assert push_res.status_code == 200
    assert push_res.json()["status"] == "sent"


@pytest.mark.asyncio
async def test_get_pair_messages(client, sample_content):
    await client.post("/api/nfc/bind", json={
        "nfc_id": "tag_e_001", "mode": "gift", "content_id": str(sample_content.id)
    })
    await client.post("/api/nfc/bind", json={
        "nfc_id": "tag_f_001", "mode": "gift", "content_id": str(sample_content.id)
    })
    pair_res = await client.post("/api/pair/create", json={
        "nfc_id_a": "tag_e_001",
        "nfc_id_b": "tag_f_001",
    })
    pair_id = pair_res.json()["id"]

    content_res = await client.post("/api/contents", json={
        "type": "card", "title": "Test Push", "content_url": "Hello!", "category": "greeting"
    })
    await client.post(f"/api/pair/{pair_id}/push", json={
        "from_user_id": None, "to_nfc_id": "tag_f_001", "content_id": content_res.json()["id"]
    })

    msgs_res = await client.get(f"/api/pair/{pair_id}/messages")
    assert msgs_res.status_code == 200
    msgs = msgs_res.json()
    assert len(msgs) >= 1
    assert msgs[0]["content"]["title"] == "Test Push"
