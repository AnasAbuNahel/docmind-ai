import io

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app import create_app
from app.config import TestConfig
from app.extensions import db

HANDBOOK = """Remote work policy

Employees may work remotely up to three days per week. Core collaboration hours are
10:00 to 15:00 in the company time zone, and cameras should be on for team meetings.

Annual leave

Every full-time employee receives 24 days of paid annual leave per year. Unused leave can
be carried over until the end of March of the following year.

Equipment

The company provides a laptop and a 400 USD home-office stipend in the first month."""


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def csrf(client) -> dict:
    cookie = client.get_cookie("csrf_access_token")
    return {"X-CSRF-TOKEN": cookie.value} if cookie else {}


def register(client, email="ana@example.com", password="s3cure-pass"):
    res = client.post("/api/auth/register", json={"email": email, "password": password})
    assert res.status_code == 201, res.get_json()
    return res


@pytest.fixture
def auth_client(client):
    register(client)
    return client


def upload_text(client, text=HANDBOOK, name="handbook.md"):
    return client.post(
        "/api/documents",
        data={"file": (io.BytesIO(text.encode()), name)},
        headers=csrf(client),
        content_type="multipart/form-data",
    )


def make_pdf(pages: list[str]) -> bytes:
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    for text in pages:
        y = 800
        for line in text.splitlines():
            pdf.drawString(40, y, line)
            y -= 16
        pdf.showPage()
    pdf.save()
    return buf.getvalue()


def read_sse(response) -> list[tuple[str, dict]]:
    import json

    events = []
    for block in response.get_data(as_text=True).strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events
