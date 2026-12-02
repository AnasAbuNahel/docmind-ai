import httpx
from conftest import csrf, read_sse, register, upload_text

from app.services.embeddings import Embedder


class FakeAnswerer:
    mode = "claude"

    def __init__(self):
        self.calls = []

    def stream(self, question, sources, history):
        self.calls.append((question, sources, history))
        yield "Employees get 24 days "
        yield "of annual leave [1]."


def ask(client, question, **extra):
    return client.post(
        "/api/conversations/ask", json={"question": question, **extra}, headers=csrf(client)
    )


def test_ask_streams_sources_tokens_and_persists(auth_client, app):
    fake = FakeAnswerer()
    app.extensions["docmind_answerer"] = fake
    upload_text(auth_client)
    res = ask(auth_client, "How many days of annual leave do I get?")
    assert res.mimetype == "text/event-stream"
    events = read_sse(res)
    kinds = [e for e, _ in events]
    assert kinds[0] == "meta" and kinds[1] == "sources" and kinds[-1] == "done"
    sources = events[1][1]["sources"]
    assert "24 days" in sources[0]["excerpt"]
    assert "".join(d["text"] for e, d in events if e == "token") == (
        "Employees get 24 days of annual leave [1]."
    )

    conv_id = events[0][1]["conversation_id"]
    detail = auth_client.get(f"/api/conversations/{conv_id}").get_json()
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
    assert detail["messages"][1]["sources"][0]["number"] == 1


def test_follow_up_sends_history(auth_client, app):
    fake = FakeAnswerer()
    app.extensions["docmind_answerer"] = fake
    upload_text(auth_client)
    conv_id = read_sse(ask(auth_client, "annual leave?"))[0][1]["conversation_id"]
    read_sse(ask(auth_client, "and carry over?", conversation_id=conv_id))
    history = fake.calls[1][2]
    assert [h["role"] for h in history] == ["user", "assistant"]


def test_demo_mode_answers_with_citations(auth_client):
    upload_text(auth_client)
    events = read_sse(ask(auth_client, "What is the home office stipend?"))
    assert events[0][1]["mode"] == "demo"
    text = "".join(d["text"] for e, d in events if e == "token")
    assert "400 USD" in text and "[1]" in text


def test_search_is_scoped_to_owner(client, app):
    app.extensions["docmind_answerer"] = FakeAnswerer()
    register(client, "owner@example.com")
    upload_text(client)
    client.post("/api/auth/logout")
    register(client, "other@example.com")
    events = read_sse(ask(client, "annual leave"))
    assert events[1][1]["sources"] == []


def test_filter_by_document(auth_client, app):
    app.extensions["docmind_answerer"] = FakeAnswerer()
    upload_text(auth_client)
    other = upload_text(auth_client, "Annual leave is unrelated here: cafeteria menu.", "menu.txt")
    only = other.get_json()["document"]["id"]
    sources = read_sse(ask(auth_client, "annual leave", document_ids=[only]))[1][1]["sources"]
    assert {s["document_id"] for s in sources} == {only}


def test_cannot_continue_someone_elses_conversation(client, app):
    app.extensions["docmind_answerer"] = FakeAnswerer()
    register(client, "owner@example.com")
    conv_id = read_sse(ask(client, "hello"))[0][1]["conversation_id"]
    client.post("/api/auth/logout")
    register(client, "other@example.com")
    assert ask(client, "hi", conversation_id=conv_id).status_code == 404
    assert client.get(f"/api/conversations/{conv_id}").status_code == 404


def test_question_validation(auth_client):
    assert ask(auth_client, "   ").status_code == 422
    assert ask(auth_client, "x" * 5000).status_code == 422


def test_rename_and_delete_conversation(auth_client, app):
    app.extensions["docmind_answerer"] = FakeAnswerer()
    conv_id = read_sse(ask(auth_client, "hello"))[0][1]["conversation_id"]
    res = auth_client.patch(
        f"/api/conversations/{conv_id}", json={"title": "Leave"}, headers=csrf(auth_client)
    )
    assert res.get_json()["conversation"]["title"] == "Leave"
    assert (
        auth_client.delete(f"/api/conversations/{conv_id}", headers=csrf(auth_client)).status_code
        == 204
    )
    assert auth_client.get("/api/conversations").get_json()["conversations"] == []


def test_hybrid_search_uses_embeddings(auth_client, app):
    """With an embedder configured, chunks store vectors and the query is embedded."""

    def handler(request: httpx.Request) -> httpx.Response:
        payload = __import__("json").loads(request.content)
        vecs = [[1.0, 0.0] if "leave" in t.lower() else [0.0, 1.0] for t in payload["input"]]
        return httpx.Response(
            200, json={"data": [{"index": i, "embedding": v} for i, v in enumerate(vecs)]}
        )

    app.extensions["docmind_embedder"] = Embedder(
        "test-key", "voyage-3.5", client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    app.extensions["docmind_answerer"] = FakeAnswerer()
    doc = upload_text(auth_client).get_json()["document"]
    assert doc["semantic"] is True
    sources = read_sse(ask(auth_client, "leave"))[1][1]["sources"]
    assert "leave" in sources[0]["excerpt"].lower()


def test_embedding_outage_falls_back_to_keywords(auth_client, app):
    def handler(_request):
        return httpx.Response(503)

    app.extensions["docmind_embedder"] = Embedder(
        "test-key", "voyage-3.5", client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    doc = upload_text(auth_client).get_json()["document"]
    assert doc["semantic"] is False
