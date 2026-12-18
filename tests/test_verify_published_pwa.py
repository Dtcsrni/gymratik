from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from scripts import verify_published_pwa as verifier


VERSION = {"version": "1.2.3"}
MANIFEST = {
    "schemaVersion": 1,
    "version": "1.2.3",
    "buildId": "abc123",
    "resources": [{"url": "./index.html", "sha256": "a" * 64, "size": 1}],
}


class PublishedPwaVerificationTests(unittest.TestCase):
    def test_metadata_and_every_manifest_resource_are_checked(self) -> None:
        def fetch(url: str, method: str = "GET") -> bytes:
            if url.startswith("https://example.test/app-version.json"):
                return json.dumps(VERSION).encode()
            if url.startswith("https://example.test/release-manifest.json"):
                return json.dumps(MANIFEST).encode()
            if url.startswith("https://example.test/sw.js"):
                return b'const APP_VERSION = "1.2.3";\nconst BUILD_ID = "abc123";'
            if url.startswith("https://example.test/index.html"):
                return b'<span>Gymratik v1.2.3</span>'
            if url == "https://example.test/index.html?pwa_verify=abc123" and method == "HEAD":
                return b""
            raise AssertionError(f"Solicitud inesperada: {method} {url}")

        with patch.object(verifier, "_fetch", side_effect=fetch):
            self.assertEqual(verifier.verify_once("https://example.test/", VERSION, MANIFEST), 1)

    def test_manifest_mismatch_fails_before_asset_checks(self) -> None:
        with patch.object(verifier, "_json_at", side_effect=[VERSION, {**MANIFEST, "buildId": "old"}]), patch.object(
            verifier, "_fetch"
        ) as fetch:
            with self.assertRaisesRegex(verifier.VerificationError, "no coincide con el commit"):
                verifier._check_metadata("https://example.test/", VERSION, MANIFEST)
        fetch.assert_not_called()

    def test_unavailable_precached_resource_fails_the_gate(self) -> None:
        with patch.object(verifier, "_fetch", side_effect=verifier.VerificationError("HTTP 404")):
            with self.assertRaisesRegex(verifier.VerificationError, "1 recursos precargados fallaron"):
                verifier._check_resources("https://example.test/", MANIFEST)

    def test_external_or_absolute_manifest_paths_are_rejected(self) -> None:
        for path in (
            "https://evil.test/file",
            "/outside",
            "./file?x=1",
            "./../outside",
            "./%2e%2e/outside",
        ):
            with self.subTest(path=path), self.assertRaises(verifier.VerificationError):
                verifier._url("https://example.test/gymratik/", path)


if __name__ == "__main__":
    unittest.main()
