"""The UI server: the token gate and the read-only endpoints. No browser involved."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from misra_cli import ui


@pytest.fixture(scope="module")
def server():
    ui.Handler.token = "test-token"
    srv = ui.ThreadingHTTPServer(("127.0.0.1", 0), ui.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()
    srv.server_close()


def get(url: str):
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.status, r.read().decode("utf-8")


def test_loopback_only(server):
    assert server.startswith("http://127.0.0.1:")


@pytest.mark.parametrize("path", ["/", "/api/meta", "/api/rules", "/api/matrix", "/api/gep"])
def test_without_the_token_everything_is_refused(server, path):
    with pytest.raises(urllib.error.HTTPError) as exc:
        get(server + path)
    assert exc.value.code == 403


def test_page_is_served_with_the_token_substituted(server):
    status, body = get(server + "/?t=test-token")
    assert status == 200
    assert "__TOKEN__" not in body
    assert "test-token" in body


def test_meta_reports_every_edition(server):
    _, body = get(server + "/api/meta?t=test-token")
    meta = json.loads(body)
    assert set(meta["editions"]) == {"2004", "2023", "2025"}
    assert meta["editions"]["2023"]["rules"] == 200
    assert "ok" in meta["cppcheck"]


def test_rules_endpoint_filters(server):
    _, body = get(server + "/api/rules?t=test-token&edition=2023&category=mandatory")
    found = json.loads(body)
    assert found and all(r["category"] == "Mandatory" for r in found)


def test_matrix_downloads_a_row_per_guideline(server):
    _, body = get(server + "/api/matrix?t=test-token&edition=2023&format=csv")
    assert len(body.strip().splitlines()) == 222  # 221 guidelines + header


def test_enforcement_plan_downloads(server):
    _, body = get(server + "/api/gep?t=test-token&edition=2023&format=csv")
    assert body.startswith("Guideline,MISRA Category,Compiler")
    assert len(body.strip().splitlines()) == 222


def test_unknown_edition_is_an_error_not_a_crash(server):
    with pytest.raises(urllib.error.HTTPError) as exc:
        get(server + "/api/rules?t=test-token&edition=1999")
    assert exc.value.code == 400


def test_check_needs_a_path(server):
    req = urllib.request.Request(
        server + "/api/check?t=test-token",
        data=b"{}",
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(req, timeout=10)
    assert exc.value.code == 400
