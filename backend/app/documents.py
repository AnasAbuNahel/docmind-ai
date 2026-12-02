from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import jwt_required
from werkzeug.utils import secure_filename

from .auth import current_user
from .errors import ApiError
from .extensions import db, limiter
from .models import Chunk, Document
from .services.ingest import ALLOWED, IngestError, chunk_pages, detect_type, extract_pages
from .services.retrieval import tokenize
from .services.search import get_embedder

bp = Blueprint("documents", __name__, url_prefix="/api/documents")


def _owned(doc_id: int) -> Document:
    doc = db.session.get(Document, doc_id)
    if doc is None or doc.owner_id != current_user().id:
        raise ApiError("Document not found.", 404)  # same answer for "not yours" (no IDOR leak)
    return doc


@bp.get("")
@jwt_required()
def list_documents():
    user = current_user()
    docs = db.session.scalars(
        db.select(Document).filter_by(owner_id=user.id).order_by(Document.created_at.desc())
    )
    return jsonify(documents=[d.to_dict() for d in docs])


@bp.post("")
@jwt_required()
@limiter.limit("20 per minute")
def upload():
    user = current_user()
    file = request.files.get("file")
    if file is None or not file.filename:
        raise ApiError("Choose a file to upload.")
    count = db.session.scalar(db.select(db.func.count(Document.id)).filter_by(owner_id=user.id))
    if count >= current_app.config["MAX_DOCUMENTS_PER_USER"]:
        raise ApiError("Document limit reached. Delete a document first.", 403)

    filename = secure_filename(file.filename) or "document"
    data = file.read()
    try:
        ext = detect_type(filename, data[:4096])
        pages = extract_pages(data, ext)
    except IngestError as exc:
        raise ApiError(str(exc), 422) from exc
    pieces = chunk_pages(pages)

    title = (request.form.get("title") or filename.rsplit(".", 1)[0]).strip()[:255]
    doc = Document(
        owner_id=user.id,
        title=title or "Untitled",
        filename=filename,
        mime_type=ALLOWED[ext],
        size_bytes=len(data),
        pages=len(pages),
        chunk_count=len(pieces),
    )
    db.session.add(doc)
    db.session.flush()

    vectors = get_embedder().embed([p.text for p in pieces], input_type="document")
    doc.has_embeddings = bool(vectors)
    db.session.add_all(
        Chunk(
            document_id=doc.id,
            owner_id=user.id,
            position=p.position,
            page=p.page,
            text=p.text,
            token_count=len(tokenize(p.text)),
            embedding=vectors[i] if vectors else None,
        )
        for i, p in enumerate(pieces)
    )
    db.session.commit()
    return jsonify(document=doc.to_dict()), 201


@bp.get("/<int:doc_id>")
@jwt_required()
def get_document(doc_id: int):
    doc = _owned(doc_id)
    preview = [{"page": c.page, "text": c.text} for c in doc.chunks[:3]]
    return jsonify(document=doc.to_dict(), preview=preview)


@bp.delete("/<int:doc_id>")
@jwt_required()
def delete_document(doc_id: int):
    db.session.delete(_owned(doc_id))
    db.session.commit()
    return "", 204
