from fastapi.testclient import TestClient

from life_lab.api.app import app

client = TestClient(app)


def test_health_rules_and_patterns():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    rules = client.get("/api/rules")
    assert rules.status_code == 200
    assert len(rules.json()["rules"]) >= 8

    valid = client.post("/api/rules/validate", json={"rule": "B36/S23"})
    assert valid.status_code == 200
    assert valid.json()["valid"] is True

    bad = client.post("/api/rules/validate", json={"rule": "invalid!!!"})
    assert bad.status_code == 400

    patterns = client.get("/api/patterns")
    assert patterns.status_code == 200
    assert any(p["id"] == "wireworld_xor_gate" for p in patterns.json()["patterns"])


def test_codecs_analyze_benchmark_and_sweep_endpoints():
    enc = client.post(
        "/api/codecs/encode",
        json={
            "format": "golx",
            "rows": 10,
            "cols": 10,
            "cells": [[1, 2, 1], [2, 3, 1]],
            "constraints": [[1, 2, 1], [5, 5, 2]],
            "rule": "B3/S23",
            "name": "API Test",
        },
    )
    assert enc.status_code == 200
    golx_content = enc.json()["content"]

    dec = client.post("/api/codecs/decode", json={"format": "golx", "content": golx_content})
    assert dec.status_code == 200
    assert dec.json()["name"] == "API Test"
    assert len(dec.json()["constraints"]) == 2

    an = client.post(
        "/api/analyze",
        json={
            "rows": 12,
            "cols": 12,
            "rule": "B3/S23",
            "topology": "finite",
            "generations": 15,
            "cells": [[5, 4, 1], [5, 5, 1], [5, 6, 1]],
        },
    )
    assert an.status_code == 200
    assert an.json()["cycle"]["status"] == "oscillator"
    assert an.json()["cycle"]["period"] == 2

    bench = client.post(
        "/api/benchmark",
        json={"rows": 20, "cols": 20, "generations": 10, "density": 0.25, "include_naive": True},
    )
    assert bench.status_code == 200
    assert bench.json()["exact_parity"] is True

    sweep = client.post(
        "/api/sweep",
        json={"rows": 16, "cols": 16, "generations": 20, "trials": 1, "densities": [0.1, 0.3]},
    )
    assert sweep.status_code == 200
    assert len(sweep.json()["points"]) == 2


def test_websocket_simulate_session():
    with client.websocket_connect("/ws/simulate") as ws:
        ws.send_json(
            {
                "action": "init",
                "rows": 10,
                "cols": 10,
                "rule": "B3/S23",
                "topology": "finite",
                "cells": [[5, 4, 1], [5, 5, 1], [5, 6, 1]],
            }
        )
        msg0 = ws.receive_json()
        assert msg0["type"] == "state"
        assert msg0["population"] == 3

        ws.send_json({"action": "step", "steps": 2})
        msg2 = ws.receive_json()
        assert msg2["generation"] == 2
        assert msg2["population"] == 3


def test_spa_static_serving_and_api_404_isolation():
    from pathlib import Path
    import tempfile
    from fastapi import FastAPI
    from life_lab.api.app import configure_static_frontend

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "index.html").write_text("<html><body>Life Lab SPA</body></html>", encoding="utf-8")
        (root / "assets").mkdir()
        (root / "assets" / "app.js").write_text("console.log('ok');", encoding="utf-8")

        isolated_app = FastAPI()

        @isolated_app.get("/api/ping")
        def ping():
            return {"pong": True}

        mounted = configure_static_frontend(isolated_app, static_dir=root)
        assert mounted == root

        c = TestClient(isolated_app)
        assert c.get("/").status_code == 200
        assert "Life Lab SPA" in c.get("/").text
        assert c.get("/assets/app.js").status_code == 200
        assert c.get("/api/ping").json() == {"pong": True}
        assert c.get("/api/does-not-exist").status_code == 404

