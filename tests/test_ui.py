"""The web UI is served by the app, and API routes still take precedence."""

import re

from fastapi.testclient import TestClient

from app.main import app


def test_ui_is_served_at_root_with_its_assets():
    with TestClient(app) as client:
        r = client.get("/")
        assert r.status_code == 200
        assert "text/html" in r.headers["content-type"]
        assert "<title>AskDocs" in r.text
        assets = re.findall(r'(?:src|href)="(/[^"]+\.(?:js|css|svg))"', r.text)
        assert {"/app.js", "/styles.css", "/favicon.svg"} <= set(assets)
        for asset in assets:
            assert client.get(asset).status_code == 200, asset


def test_api_routes_win_over_the_ui_mount():
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        assert client.get("/metrics").status_code == 200
        assert client.get("/does-not-exist").status_code == 404
