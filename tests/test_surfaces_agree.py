"""Library and HTTP are one brain."""

from __future__ import annotations

import unittest

import pytest

from tests.conftest import git_repo


class FastApiTransport:
    def __init__(self, app):
        from fastapi.testclient import TestClient

        self.client = TestClient(app)

    def request(self, method, path, body=None):
        kwargs = {}
        if body is not None:
            kwargs["json"] = body
        resp = self.client.request(method.upper(), path, **kwargs)
        if not resp.content:
            return resp.status_code, {}
        try:
            return resp.status_code, resp.json()
        except ValueError:
            return resp.status_code, {"error": "http_error", "message": resp.text}


class BothSurfaces(unittest.TestCase):
    def setUp(self):
        pytest.importorskip("fastapi", reason="install sov-manual[server]")
        from sov_manual.local import LocalManualPort
        from sov_manual.server import create_app
        from sov_manual.webapi.client import HttpManualPort

        self.lib = LocalManualPort()
        self.http = HttpManualPort(FastApiTransport(create_app(port=self.lib)))

    def test_health_agrees(self):
        a = self.lib.health()
        b = self.http.health()
        self.assertEqual(a["ok"], b["ok"])
        self.assertEqual(a["service"], b["service"])
        self.assertTrue(a["ok"])

    def test_deep_health_agrees(self):
        a = self.lib.health(deep=True)
        b = self.http.health(deep=True)
        self.assertEqual(a.get("skew_status"), b.get("skew_status"))

    def test_inspect_agrees(self):
        import tempfile
        from pathlib import Path

        tmp = Path(tempfile.mkdtemp())
        repo = git_repo(tmp)
        out_a = str(tmp / "a")
        out_b = str(tmp / "b")
        a = self.lib.inspect(str(repo), output=out_a)
        b = self.http.inspect(str(repo), output=out_b)
        self.assertEqual(a["product"]["name"], b["product"]["name"])
        self.assertEqual(
            [c["token"] for c in a["conflicts"]],
            [c["token"] for c in b["conflicts"]],
        )

    def test_exercise_off_agrees(self):
        import tempfile
        from pathlib import Path

        tmp = Path(tempfile.mkdtemp())
        repo = git_repo(tmp)
        cfg = {"verification": {"execute_product": "off"}}
        a = self.lib.exercise(str(repo), config=cfg, output=str(tmp / "a"))
        b = self.http.exercise(str(repo), config=cfg, output=str(tmp / "b"))
        self.assertEqual(a.get("product", {}).get("name"), b.get("product", {}).get("name"))
        self.assertEqual(a.get("exercise"), b.get("exercise"))

    def test_rules_index_agrees(self):
        a = self.lib.rules_index()
        b = self.http.rules_index()
        self.assertEqual([s["id"] for s in a["sections"][:8]], [s["id"] for s in b["sections"][:8]])
        self.assertIn("13.5", {s["id"] for s in a["sections"]})

    def test_lint_agrees(self):
        import tempfile
        from pathlib import Path

        tmp = Path(tempfile.mkdtemp())
        repo = git_repo(tmp)
        cfg = {"verification": {"execute_product": "off"}}
        self.lib.build(str(repo), config=cfg, output=str(tmp / "a"))
        a = self.lib.lint(str(tmp / "a"))
        b = self.http.lint(str(tmp / "a"))
        self.assertEqual(a["status"], b["status"])
        self.assertEqual(a["ok"], b["ok"])
