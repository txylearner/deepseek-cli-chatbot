"""前端托管：Vue 构建产物、深链回退、旧页面兜底，以及接口不受影响。"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from chatbot.app import create_app

INDEX_HTML = """<!doctype html>
<html lang="zh-CN">
  <head><title>DeepSeek Agent</title></head>
  <body>
    <div id="app"></div>
    <script type="module" src="/assets/app.js"></script>
  </body>
</html>
"""


def make_dist(base: Path) -> Path:
    """造一个最小 dist：只验证托管与回退，不依赖真实 npm build。"""
    dist = base / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")
    return dist


@pytest.fixture
def spa_client(tmp_path):
    app = create_app(frontend_dir=make_dist(tmp_path))
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_spa_index_is_served(spa_client) -> None:
    response = spa_client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert 'id="app"' in response.text


def test_spa_deep_link_falls_back_to_index(spa_client) -> None:
    """/chat/u1 直接刷新不能 404：history 模式靠服务端回退到 index.html。"""
    for path in ("/chat/u1", "/about", "/no-such-page"):
        response = spa_client.get(path)
        assert response.status_code == 200
        assert 'id="app"' in response.text


def test_spa_assets_are_served(spa_client) -> None:
    response = spa_client.get("/assets/app.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "console.log" in response.text


def test_old_static_page_is_fallback_without_build(tmp_path) -> None:
    """没跑 npm run build 时，8000 仍能打开旧的单文件聊天页。"""
    app = create_app(frontend_dir=tmp_path / "missing")
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "DeepSeek 对话助手" in response.text


def test_api_and_docs_still_reachable(spa_client) -> None:
    assert spa_client.get("/health").json()["status"] == "ok"
    assert spa_client.get("/api/health").json()["status"] == "ok"
    assert spa_client.get("/docs").status_code == 200
    assert spa_client.get("/openapi.json").status_code == 200


def test_spa_page_does_not_leak_api_key(spa_client) -> None:
    response = spa_client.get("/")

    assert "sk-test" not in response.text
    assert "CHATBOT_API_KEY" not in response.text


def test_old_page_does_not_leak_api_key(tmp_path) -> None:
    app = create_app(frontend_dir=tmp_path / "missing")
    with TestClient(app) as client:
        response = client.get("/")

    assert "sk-test" not in response.text
    assert "API_KEY" not in response.text
