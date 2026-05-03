import pytest


@pytest.mark.asyncio
async def test_presign_upload(client):
    res = await client.post(
        "/api/upload/presign",
        json={"filename": "test_video.mp4", "type": "video"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "upload_id" in data
    assert "upload_url" in data
    assert "file_url" in data
    assert data["file_url"].endswith(".mp4")


@pytest.mark.asyncio
async def test_upload_file(client):
    presign_res = await client.post(
        "/api/upload/presign",
        json={"filename": "test_video.mp4", "type": "video"},
    )
    upload_data = presign_res.json()

    mp4_bytes = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42" + b"\x00" * 100
    files = {"file": ("test_video.mp4", mp4_bytes, "video/mp4")}
    upload_res = await client.put(upload_data["upload_url"], files=files)
    assert upload_res.status_code == 200


@pytest.mark.asyncio
async def test_complete_upload(client):
    presign_res = await client.post(
        "/api/upload/presign",
        json={"filename": "test_video.mp4", "type": "video"},
    )
    upload_data = presign_res.json()

    complete_res = await client.post(
        f"/api/upload/{upload_data['upload_id']}/complete"
    )
    assert complete_res.status_code == 200
    data = complete_res.json()
    assert data["status"] == "ready"
    assert data["file_url"] == upload_data["file_url"]
