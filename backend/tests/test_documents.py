import io

from conftest import csrf, make_pdf, register, upload_text

from app.extensions import db
from app.models import Chunk


def test_upload_markdown_creates_chunks(auth_client):
    res = upload_text(auth_client)
    assert res.status_code == 201, res.get_json()
    doc = res.get_json()["document"]
    assert doc["title"] == "handbook"
    assert doc["chunk_count"] >= 1
    assert doc["semantic"] is False
    assert len(auth_client.get("/api/documents").get_json()["documents"]) == 1


def test_upload_pdf_keeps_page_numbers(auth_client):
    pdf = make_pdf(["Page one talks about onboarding.", "Page two covers the refund policy."])
    res = auth_client.post(
        "/api/documents",
        data={"file": (io.BytesIO(pdf), "guide.pdf")},
        headers=csrf(auth_client),
        content_type="multipart/form-data",
    )
    assert res.status_code == 201, res.get_json()
    assert res.get_json()["document"]["pages"] == 2
    pages = {c.page for c in db.session.scalars(db.select(Chunk))}
    assert pages == {1, 2}


def test_rejects_disguised_file(auth_client):
    res = auth_client.post(
        "/api/documents",
        data={"file": (io.BytesIO(b"MZ\x90\x00 not a pdf"), "invoice.pdf")},
        headers=csrf(auth_client),
        content_type="multipart/form-data",
    )
    assert res.status_code == 422


def test_rejects_unsupported_extension(auth_client):
    res = upload_text(auth_client, "x", name="script.exe")
    assert res.status_code == 422


def test_rejects_too_large(auth_client, app):
    app.config["MAX_CONTENT_LENGTH"] = 1024
    res = upload_text(auth_client, "a" * 5000)
    assert res.status_code == 413


def test_documents_are_private(client):
    register(client, "owner@example.com")
    doc_id = upload_text(client).get_json()["document"]["id"]
    client.post("/api/auth/logout")
    register(client, "intruder@example.com")
    assert client.get(f"/api/documents/{doc_id}").status_code == 404
    assert client.delete(f"/api/documents/{doc_id}", headers=csrf(client)).status_code == 404
    assert client.get("/api/documents").get_json()["documents"] == []


def test_delete_removes_chunks(auth_client):
    doc_id = upload_text(auth_client).get_json()["document"]["id"]
    assert (
        auth_client.delete(f"/api/documents/{doc_id}", headers=csrf(auth_client)).status_code == 204
    )
    assert db.session.scalar(db.select(db.func.count(Chunk.id))) == 0


def test_document_requires_login(client):
    assert client.get("/api/documents").status_code == 401
