from __future__ import annotations

import base64
import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from scripts.externalize_routine_images import externalize_routine_images


PNG_PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+lS8sAAAAASUVORK5CYII="
)


class ExternalizeRoutineImageTests(unittest.TestCase):
    def test_extracts_deduplicates_and_adds_lazy_async_without_changing_bytes(self) -> None:
        uri = "data:image/png;base64," + base64.b64encode(PNG_PIXEL).decode("ascii")
        with tempfile.TemporaryDirectory() as directory:
            routine_root = Path(directory)
            canonical = routine_root / "canonicas" / "day1.html"
            canonical.parent.mkdir()
            canonical.write_text(
                f'<img alt="uno" src="{uri}"><img alt="dos" loading="lazy" src="{uri}">',
                encoding="utf-8",
            )

            changed = externalize_routine_images(canonical, routine_root)
            result = canonical.read_text(encoding="utf-8")
            paths = [part.split('src="', 1)[1].split('"', 1)[0] for part in result.split("<img")[1:]]
            asset = (canonical.parent / paths[0]).resolve()

            self.assertEqual(changed, 2)
            self.assertEqual(paths[0], paths[1])
            self.assertEqual(asset.read_bytes(), PNG_PIXEL)
            self.assertIn(hashlib.sha256(PNG_PIXEL).hexdigest(), asset.name)
            self.assertEqual(result.count('loading="lazy"'), 2)
            self.assertEqual(result.count('decoding="async"'), 2)
            self.assertNotIn("data:image/", result)
            self.assertEqual(externalize_routine_images(canonical, routine_root), 0)

    def test_corrects_legacy_mime_from_encoded_webp_signature(self) -> None:
        webp = b"RIFF" + struct.pack("<I", 20) + b"WEBP" + b"VP8 " + b"12345678"
        uri = "data:image/jpeg;base64," + base64.b64encode(webp).decode("ascii")
        with tempfile.TemporaryDirectory() as directory:
            routine_root = Path(directory)
            canonical = routine_root / "canonicas" / "day2.html"
            canonical.parent.mkdir()
            canonical.write_text(f'<img alt="máquina" src="{uri}">', encoding="utf-8")

            externalize_routine_images(canonical, routine_root)
            result = canonical.read_text(encoding="utf-8")
            asset_path = (canonical.parent / result.split('src="', 1)[1].split('"', 1)[0]).resolve()

            self.assertEqual(asset_path.suffix, ".webp")
            self.assertEqual(asset_path.read_bytes(), webp)
            self.assertIn('loading="lazy"', result)

    def test_rejects_unsupported_payload_before_rewriting_html(self) -> None:
        uri = "data:image/png;base64," + base64.b64encode(b"not an image").decode("ascii")
        with tempfile.TemporaryDirectory() as directory:
            routine_root = Path(directory)
            canonical = routine_root / "canonicas" / "day3.html"
            canonical.parent.mkdir()
            original = f'<img alt="inválida" src="{uri}">'
            canonical.write_text(original, encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "firma PNG, JPEG o WebP"):
                externalize_routine_images(canonical, routine_root)

            self.assertEqual(canonical.read_text(encoding="utf-8"), original)
            self.assertFalse((routine_root / "recursos_embebidos").exists())

    def test_rejects_html_outside_routine_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside.html"
            outside.write_text("<html></html>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "dentro de la raíz"):
                externalize_routine_images(outside, root / "routines")


if __name__ == "__main__":
    unittest.main()
