from __future__ import annotations

import os
import unittest
from unittest import mock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from catlabel.__main__ import browser_launch_enabled
from catlabel.api.security import LocalSecurityMiddleware
from catlabel.core.server_security import INGRESS_PROXY_HOST, ServerSecurity

CLIENT = {"X-CatLabel-Client": "1"}
# The Supervisor proxy reaches the add-on by container address and forwards the
# browser's Origin, so neither matches the bind address.
INGRESS_HEADERS = {
    **CLIENT,
    "Host": "172.30.33.5:8099",
    "Origin": "https://home.example",
}


def ingress_client(settings: ServerSecurity, client_host: str) -> TestClient:
    app = FastAPI()

    @app.get("/api/action")
    def action():
        return {"status": "ok"}

    app.add_middleware(LocalSecurityMiddleware, settings=settings)
    return TestClient(app, client=(client_host, 50000))


class BrowserLaunchTests(unittest.TestCase):
    def test_enabled_by_default(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertTrue(browser_launch_enabled())

    def test_disabled_by_environment(self) -> None:
        with mock.patch.dict(os.environ, {"CATLABEL_NO_BROWSER": "1"}, clear=True):
            self.assertFalse(browser_launch_enabled())

    def test_blank_value_leaves_it_enabled(self) -> None:
        with mock.patch.dict(os.environ, {"CATLABEL_NO_BROWSER": ""}, clear=True):
            self.assertTrue(browser_launch_enabled())


class IngressSettingsTests(unittest.TestCase):
    def test_switch_is_off_by_default(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(ServerSecurity.from_environment().ingress_only)

    def test_switch_follows_environment(self) -> None:
        environment = {"CATLABEL_INGRESS_ONLY": "1", "CATLABEL_HOST": "0.0.0.0"}
        with mock.patch.dict(os.environ, environment, clear=True):
            settings = ServerSecurity.from_environment()
        self.assertTrue(settings.ingress_only)
        self.assertEqual(settings.host, "0.0.0.0")

    def test_ingress_allows_binding_without_token_or_origins(self) -> None:
        ServerSecurity(host="0.0.0.0", ingress_only=True)

    def test_lan_binding_without_ingress_still_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            ServerSecurity(host="0.0.0.0")

    def test_supervisor_proxy_and_loopback_are_the_only_clients(self) -> None:
        settings = ServerSecurity(host="0.0.0.0", ingress_only=True)
        self.assertTrue(settings.permits_client(INGRESS_PROXY_HOST))
        self.assertTrue(settings.permits_client("127.0.0.1"))
        self.assertTrue(settings.permits_client("::1"))
        for host in ("172.30.33.7", "192.168.1.50", None, ""):
            with self.subTest(host=host):
                self.assertFalse(settings.permits_client(host))

    def test_without_ingress_every_client_is_permitted(self) -> None:
        self.assertTrue(ServerSecurity().permits_client("192.168.1.50"))


class IngressMiddlewareTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = ServerSecurity(host="0.0.0.0", ingress_only=True)

    def test_proxied_request_reaches_the_handler(self) -> None:
        client = ingress_client(self.settings, INGRESS_PROXY_HOST)
        response = client.get("/api/action", headers=INGRESS_HEADERS)
        self.assertEqual(response.status_code, 200)

    def test_other_addons_are_refused(self) -> None:
        client = ingress_client(self.settings, "172.30.33.7")
        response = client.get("/api/action", headers=INGRESS_HEADERS)
        self.assertEqual(response.status_code, 403)

    def test_client_header_is_still_required(self) -> None:
        client = ingress_client(self.settings, INGRESS_PROXY_HOST)
        headers = {k: v for k, v in INGRESS_HEADERS.items() if k not in CLIENT}
        self.assertEqual(client.get("/api/action", headers=headers).status_code, 403)


if __name__ == "__main__":
    unittest.main()
