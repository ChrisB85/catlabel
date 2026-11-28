from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from catlabel.api.frontend_files import FrontendFiles


class FrontendCachingTests(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        root = Path(self._directory.name)
        (root / "assets").mkdir()
        (root / "index.html").write_text("<!doctype html>", encoding="utf-8")
        (root / "assets" / "index-abc123.js").write_text("export {}", encoding="utf-8")
        app = FastAPI()
        app.mount("/", FrontendFiles(directory=str(root), html=True), name="frontend")
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def test_the_page_is_revalidated_so_an_update_replaces_the_old_bundle(self) -> None:
        # A cached page keeps pointing at the previous build's hashed bundles,
        # which an updated server no longer has.
        for path in ("/", "/index.html"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["cache-control"], "no-cache")

    def test_hashed_assets_keep_the_default_caching(self) -> None:
        response = self.client.get("/assets/index-abc123.js")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("cache-control", response.headers)


if __name__ == "__main__":
    unittest.main()
