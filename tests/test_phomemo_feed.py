from __future__ import annotations

import asyncio
import unittest
from types import SimpleNamespace

from PIL import Image

from catlabel.vendors.phomemo.client import PhomemoClient


M02_PRO = {
    "vendor": "phomemo",
    "model_id": "M02_PRO",
    "width_px": 576,
    "width_mm": 48,
    "dpi": 300,
    "media_type": "continuous",
    "protocol_family": "phomemo_m02",
    "default_energy": 6,
}


def _feed_amounts(sent: list[bytes]) -> list[int]:
    return [packet[2] for packet in sent if len(packet) == 3 and packet[:2] == b"\x1b\x4a"]


def _raster_height(sent: list[bytes]) -> int:
    headers = [p for p in sent if len(p) == 8 and p[:4] == b"\x1d\x76\x30\x00"]
    assert len(headers) == 1, f"expected one raster header, got {len(headers)}"
    return headers[0][6] | (headers[0][7] << 8)


def _m02_feed(sent: list[bytes], image_height: int) -> int:
    """The M02 feeds only through blank raster rows, never through ESC J."""
    assert _feed_amounts(sent) == [], f"unexpected ESC J feed: {_feed_amounts(sent)}"
    return _raster_height(sent) - image_height


class PhomemoFeedTests(unittest.TestCase):
    def _client(self, hardware_info: dict, feed_lines) -> PhomemoClient:
        client = PhomemoClient(
            SimpleNamespace(address="C4:B8:04:17:B8:97", name="M02 Pro"),
            hardware_info,
            None,
            SimpleNamespace(energy=0, feed_lines=feed_lines),
        )
        self.sent: list[bytes] = []

        async def capture(data: bytes) -> None:
            self.sent.append(bytes(data))

        client._send = capture
        return client

    def test_m02_feeds_the_configured_amount_as_blank_rows(self) -> None:
        # Measured on an M02 Pro: ESC J after the raster moves the paper
        # unreliably (a later job fed far less than 255 dots), while blank raster
        # rows always advance it, so the whole feed is sent as rows.
        for feed in (200, 370, 600):
            with self.subTest(feed=feed):
                client = self._client(dict(M02_PRO), feed)
                asyncio.run(client.print_images([Image.new("RGB", (576, 8), "white")]))
                self.assertEqual(_m02_feed(self.sent, 8), feed)

    def test_m_series_also_splits_long_feeds(self) -> None:
        hardware_info = dict(M02_PRO, model_id="M220", protocol_family="phomemo_m", dpi=203, width_px=576)
        client = self._client(hardware_info, 300)
        asyncio.run(client.print_images([Image.new("RGB", (576, 8), "white")]))

        self.assertEqual(_feed_amounts(self.sent), [255, 45])

    def test_zero_feed_falls_back_to_the_hardware_default(self) -> None:
        # Zero means "not configured" here, the same convention the energy setting uses.
        client = self._client(dict(M02_PRO), 0)
        asyncio.run(client.print_images([Image.new("RGB", (576, 8), "white")]))

        self.assertEqual(_m02_feed(self.sent, 8), 32)

    def test_model_specific_default_feed_is_honoured(self) -> None:
        client = self._client(dict(M02_PRO, default_feed=180), 0)
        asyncio.run(client.print_images([Image.new("RGB", (576, 8), "white")]))

        self.assertEqual(_m02_feed(self.sent, 8), 180)

    def test_model_default_outranks_the_global_setting(self) -> None:
        client = self._client(dict(M02_PRO, default_feed=180), 50)
        asyncio.run(client.print_images([Image.new("RGB", (576, 8), "white")]))

        self.assertEqual(_m02_feed(self.sent, 8), 180)

    def test_the_printer_profile_still_wins_over_the_model_default(self) -> None:
        client = PhomemoClient(
            SimpleNamespace(address="C4:B8:04:17:B8:97", name="M02 Pro"),
            dict(M02_PRO, default_feed=180),
            SimpleNamespace(feed_lines=90, energy=0),
            SimpleNamespace(energy=0, feed_lines=50),
        )
        self.sent = []

        async def capture(data: bytes) -> None:
            self.sent.append(bytes(data))

        client._send = capture
        asyncio.run(client.print_images([Image.new("RGB", (576, 8), "white")]))

        self.assertEqual(_m02_feed(self.sent, 8), 90)

    def test_models_without_a_declared_feed_keep_using_the_global_setting(self) -> None:
        client = self._client(dict(M02_PRO), 50)
        asyncio.run(client.print_images([Image.new("RGB", (576, 8), "white")]))

        self.assertEqual(_m02_feed(self.sent, 8), 50)


if __name__ == "__main__":
    unittest.main()
