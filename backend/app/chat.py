import json
import logging

from flask import Blueprint, Response, current_app, jsonify, request, stream_with_context
from flask_jwt_extended import jwt_required

from .auth import current_user
from .errors import ApiError
from .extensions import db, limiter
from .models import Conversation, Message, utcnow
from .schemas import AskIn, RenameIn
from .services.llm import AnswerError, ClaudeAnswerer, DemoAnswerer
from .services.search import search

logger = logging.getLogger(__name__)
bp = Blueprint("chat", __name__, url_prefix="/api/conversations")


def get_answerer():
    override = current_app.extensions.get("docmind_answerer")
    if override is not None:  # injected in tests
        return override
    cfg = current_app.config
    if cfg["ANTHROPIC_API_KEY"]:
        return ClaudeAnswerer(
            cfg["ANTHROPIC_API_KEY"],
            cfg["CLAUDE_MODEL"],
            cfg["CLAUDE_EFFORT"],
            cfg["CLAUDE_MAX_TOKENS"],
        )
    return DemoAnswerer()


def _owned(conv_id: int) -> Conversation:
    conv = db.session.get(Conversation, conv_id)
    if conv is None or conv.owner_id != current_user().id:
        raise ApiError("Conversation not found.", 404)
    return conv


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@bp.get("")
@jwt_required()
def list_conversations():
    convs = db.session.scalars(
        db.select(Conversation)
        .filter_by(owner_id=current_user().id)
        .order_by(Conversation.updated_at.desc())
        .limit(100)
    )
    return jsonify(conversations=[c.to_dict() for c in convs])


@bp.get("/<int:conv_id>")
@jwt_required()
def get_conversation(conv_id: int):
    conv = _owned(conv_id)
    return jsonify(conversation=conv.to_dict(), messages=[m.to_dict() for m in conv.messages])


@bp.patch("/<int:conv_id>")
@jwt_required()
def rename_conversation(conv_id: int):
    conv = _owned(conv_id)
    conv.title = RenameIn.model_validate(request.get_json(silent=True) or {}).title
    db.session.commit()
    return jsonify(conversation=conv.to_dict())


@bp.delete("/<int:conv_id>")
@jwt_required()
def delete_conversation(conv_id: int):
    db.session.delete(_owned(conv_id))
    db.session.commit()
    return "", 204


@bp.post("/ask")
@jwt_required()
@limiter.limit("20 per minute")
def ask():
    """Streams the answer as Server-Sent Events: `sources`, many `token`s, then `done`."""
    user = current_user()
    data = AskIn.model_validate(request.get_json(silent=True) or {})

    if data.conversation_id:
        conv = _owned(data.conversation_id)
    else:
        conv = Conversation(owner_id=user.id, title=data.question[:80])
        db.session.add(conv)
        db.session.flush()

    history = [{"role": m.role, "content": m.content} for m in conv.messages]
    db.session.add(Message(conversation_id=conv.id, role="user", content=data.question))
    db.session.commit()

    sources = search(user.id, data.question, data.document_ids)
    answerer = get_answerer()
    conv_id = conv.id

    @stream_with_context
    def generate():
        yield _sse("meta", {"conversation_id": conv_id, "mode": answerer.mode})
        yield _sse("sources", {"sources": [s.to_dict() for s in sources]})
        parts: list[str] = []
        try:
            for text in answerer.stream(data.question, sources, history):
                parts.append(text)
                yield _sse("token", {"text": text})
        except AnswerError as exc:
            yield _sse("error", {"error": str(exc)})
            return
        except Exception:
            logger.exception("Unexpected streaming error")
            yield _sse("error", {"error": "Something went wrong while answering."})
            return
        msg = Message(
            conversation_id=conv_id,
            role="assistant",
            content="".join(parts),
            sources=[s.to_dict() for s in sources],
            mode=answerer.mode,
        )
        db.session.add(msg)
        conversation = db.session.get(Conversation, conv_id)
        conversation.updated_at = utcnow()
        db.session.commit()
        yield _sse("done", {"message_id": msg.id})

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
