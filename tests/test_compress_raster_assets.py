from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from compress_raster_assets import _compressed_bytes, _psnr, _replace_external  # noqa: E402


class RasterCompressionTests(unittest.TestCase):
    def test_published_resource_inventory_stays_within_the_performance_budget(self) -> None:
        manifest = json.loads((ROOT / "release-manifest.json").read_text(encoding="utf-8"))
        total_bytes = sum(int(resource["size"]) for resource in manifest["resources"])
        self.assertLessEqual(total_bytes, 42_000_000, f"paquete offline: {total_bytes} bytes")

    def test_static_webp_keeps_dimensions_and_meets_fidelity_threshold(self) -> None:
        image = Image.new("RGB", (128, 128))
        pixels = image.load()
        for y in range(image.height):
            for x in range(image.width):
                pixels[x, y] = (x * 2, y * 2, (x + y) % 256)
        original = io.BytesIO()
        image.save(original, format="WEBP", lossless=True, method=6)

        compressed = _compressed_bytes(original.getvalue(), "image/webp", ".webp", quality=95)

        with Image.open(io.BytesIO(compressed)) as result:
            self.assertEqual(result.size, image.size)
            self.assertEqual(result.n_frames, 1)
        self.assertGreaterEqual(_psnr(original.getvalue(), compressed), 42.0)

    def test_animated_webp_encoding_preserves_frames_timing_and_loop(self) -> None:
        frames = [Image.new("RGB", (24, 24), color) for color in ("red", "green", "blue")]
        original = io.BytesIO()
        frames[0].save(
            original,
            format="WEBP",
            save_all=True,
            append_images=frames[1:],
            duration=[100, 200, 300],
            loop=0,
            lossless=True,
            method=6,
        )

        encoded = _compressed_bytes(original.getvalue(), "image/webp", ".webp", quality=95)
        with Image.open(io.BytesIO(original.getvalue())) as before, Image.open(io.BytesIO(encoded)) as after:
            self.assertEqual(after.n_frames, before.n_frames)
            self.assertEqual(after.info.get("loop"), before.info.get("loop"))
            self.assertEqual(
                [frame.info.get("duration") for frame in ImageSequence.Iterator(after)],
                [frame.info.get("duration") for frame in ImageSequence.Iterator(before)],
            )

    def test_apply_mode_never_rewrites_an_animated_webp(self) -> None:
        frames = [Image.new("RGB", (24, 24), color) for color in ("red", "green", "blue")]
        original = io.BytesIO()
        frames[0].save(
            original,
            format="WEBP",
            save_all=True,
            append_images=frames[1:],
            duration=[100, 200, 300],
            loop=0,
            lossless=True,
            method=6,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "animation.webp"
            path.write_bytes(original.getvalue())

            before, after, changed, reason = _replace_external(path, apply=True)

            self.assertEqual((before, after, changed, reason), (len(original.getvalue()), len(original.getvalue()), False, "animated"))
            self.assertEqual(path.read_bytes(), original.getvalue())


if __name__ == "__main__":
    unittest.main()
