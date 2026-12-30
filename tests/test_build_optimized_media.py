from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_optimized_media import (  # noqa: E402
    _write_manifest,
    _encode_gif,
    _encode_png,
    _read_frames,
    _verify_candidate,
    main,
    optimize_file,
)
from apply_optimized_media_references import load_approved_resources, rewrite_text  # noqa: E402


class OptimizedMediaTests(unittest.TestCase):
    def test_lossless_png_derivative_keeps_dimensions_pixels_and_alpha(self) -> None:
        image = Image.new("RGBA", (64, 48), (0, 0, 0, 0))
        for y in range(8, 40):
            for x in range(10, 54):
                image.putpixel((x, y), (x * 3, y * 5, (x + y) * 2, 255))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "poster.png"
            image.save(source, format="PNG")
            original = source.read_bytes()
            frames, durations, loop, metadata, _ = _read_frames(source)

            encoded = _encode_png(source, frames, metadata)
            approved, reason, minimum_psnr = _verify_candidate(
                frames,
                durations,
                loop,
                encoded,
                require_pixel_exact=True,
            )

            self.assertTrue(approved, f"{reason}: {minimum_psnr}")
            self.assertIsNone(minimum_psnr)
            self.assertEqual(source.read_bytes(), original)
            with Image.open(io.BytesIO(encoded)) as decoded:
                self.assertEqual(decoded.size, image.size)
                self.assertEqual(decoded.convert("RGBA").tobytes(), image.tobytes())

    def test_animated_gif_derivative_keeps_frame_order_timing_loop_and_alpha(self) -> None:
        frames = []
        for offset in (0, 5, 10):
            frames.append(Image.new("RGB", (128, 96), (32 + offset * 8, 140, 210)))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "motion.gif"
            frames[0].save(
                source,
                format="GIF",
                save_all=True,
                append_images=frames[1:],
                duration=[100, 120, 140],
                loop=2,
                disposal=2,
            )
            original_frames, durations, loop, metadata, _ = _read_frames(source)
            encoded = _encode_gif(original_frames, durations, loop, metadata)

            approved, reason, minimum_psnr = _verify_candidate(
                original_frames,
                durations,
                loop,
                encoded,
                require_pixel_exact=False,
            )

            self.assertTrue(approved, f"{reason}: {minimum_psnr}")
            self.assertGreaterEqual(minimum_psnr or 0, 42.0)
            with Image.open(io.BytesIO(encoded)) as decoded:
                self.assertEqual(decoded.n_frames, 3)
                self.assertEqual(decoded.info.get("loop"), 2)
                decoded_durations = []
                for index in range(decoded.n_frames):
                    decoded.seek(index)
                    decoded.load()
                    decoded_durations.append(decoded.info.get("duration"))
                self.assertEqual(decoded_durations, durations)

    def test_apply_creates_a_sidecar_and_never_rewrites_the_source(self) -> None:
        image = Image.new("RGBA", (64, 48), (0, 0, 0, 0))
        for y in range(8, 40):
            for x in range(10, 54):
                image.putpixel((x, y), (x * 3, y * 5, (x + y) * 2, 255))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "poster.png"
            image.save(source, format="PNG")
            original = source.read_bytes()

            result = optimize_file(source, apply=True)

            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(result.decision, "approved")
            self.assertEqual(result.source_bytes, len(original))
            self.assertIsNotNone(result.derivative)
            self.assertTrue(Path(result.derivative).is_file())
            self.assertEqual(Path(result.derivative).suffix, ".webp")

    def test_optimizer_does_not_chain_a_lossy_derivative(self) -> None:
        image = Image.new("RGB", (96, 72), (36, 142, 207))
        for y in range(10, 62):
            for x in range(12, 84):
                image.putpixel((x, y), ((x * 3) % 256, (y * 5) % 256, (x + y) % 256))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "poster.png"
            image.save(source, format="PNG")

            first = optimize_file(source, apply=True)
            derivative = Path(first.derivative or "")
            second = optimize_file(derivative, apply=True)

            self.assertEqual(first.decision, "approved")
            self.assertEqual(second.decision, "already-optimized")
            self.assertIsNone(second.derivative)
            self.assertFalse(derivative.with_name(derivative.name + ".optimized.webp").exists())

    def test_rebuilding_optimization_manifest_preserves_prior_approvals(self) -> None:
        image = Image.new("RGBA", (64, 48), (0, 0, 0, 0))
        for y in range(8, 40):
            for x in range(10, 54):
                image.putpixel((x, y), (x * 3, y * 5, (x + y) * 2, 255))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [root / "poster-a.png", root / "poster-b.png"]
            for source in sources:
                image.save(source, format="PNG")
            manifest = root / "media-optimization-manifest.json"
            first = optimize_file(sources[0], apply=True)
            _write_manifest(root, [first], manifest)
            existing_entries = load_approved_resources(root, manifest)

            second = optimize_file(sources[1], apply=True)
            _write_manifest(root, [second], manifest, existing_entries)

            approved = load_approved_resources(root, manifest)
            self.assertEqual({entry["source"] for entry in approved}, {"./poster-a.png", "./poster-b.png"})

    def test_cli_preserves_prior_approvals_when_only_derivatives_are_active(self) -> None:
        image = Image.new("RGBA", (64, 48), (0, 0, 0, 0))
        for y in range(8, 40):
            for x in range(10, 54):
                image.putpixel((x, y), (x * 3, y * 5, (x + y) * 2, 255))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "poster.png"
            image.save(source, format="PNG")
            approved_result = optimize_file(source, apply=True)
            optimization_manifest = root / "media-optimization-manifest.json"
            _write_manifest(root, [approved_result], optimization_manifest)
            active_derivative = Path(approved_result.derivative or "")
            (root / "manifest.webmanifest").write_text(json.dumps({"icons": []}), encoding="utf-8")
            release_manifest = root / "release-manifest.json"
            release_manifest.write_text(
                json.dumps({"resources": [{"url": "./" + active_derivative.name}]}),
                encoding="utf-8",
            )

            arguments = [
                "build_optimized_media.py",
                "--root",
                str(root),
                "--manifest",
                str(release_manifest),
                "--apply",
                "--output-manifest",
                str(optimization_manifest),
            ]
            with patch("sys.argv", arguments), redirect_stdout(io.StringIO()):
                self.assertEqual(main(), 0)

            preserved = load_approved_resources(root, optimization_manifest)
            self.assertEqual([entry["source"] for entry in preserved], ["./poster.png"])
            self.assertFalse(active_derivative.with_name(active_derivative.name + ".optimized.webp").exists())

    def test_animated_webp_and_unreviewed_formats_are_not_rewritten(self) -> None:
        frames = [Image.new("RGB", (24, 24), color) for color in ("red", "green")]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.webp"
            frames[0].save(
                path,
                format="WEBP",
                save_all=True,
                append_images=frames[1:],
                duration=[100, 200],
                loop=0,
                lossless=True,
            )
            original = path.read_bytes()

            result = optimize_file(path, apply=True)

            self.assertEqual(result.decision, "unsupported")
            self.assertIsNone(result.derivative)
            self.assertEqual(path.read_bytes(), original)

    def test_low_quality_animation_candidate_is_rejected(self) -> None:
        frames = []
        for phase in (0, 1):
            image = Image.new("RGB", (64, 64))
            for y in range(64):
                for x in range(64):
                    value = 255 if (x + y + phase) % 2 else 0
                    image.putpixel((x, y), (value, 255 - value, value))
            frames.append(image)
        encoded = io.BytesIO()
        frames[0].save(
            encoded,
            format="WEBP",
            save_all=True,
            append_images=frames[1:],
            duration=[100, 120],
            loop=0,
            quality=20,
            method=3,
        )

        approved, reason, minimum_psnr = _verify_candidate(
            frames,
            [100, 120],
            0,
            encoded.getvalue(),
            require_pixel_exact=False,
        )

        self.assertFalse(approved)
        self.assertEqual(reason, "quality")
        self.assertLess(minimum_psnr or float("inf"), 42.0)

    def test_manifest_selection_excludes_install_icons(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "assets").mkdir()
            (root / "assets/icon.png").write_bytes(b"icon")
            (root / "assets/poster.png").write_bytes(b"poster")
            (root / "manifest.webmanifest").write_text(
                json.dumps({"icons": [{"src": "./assets/icon.png"}]}), encoding="utf-8"
            )
            manifest = root / "release-manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "resources": [
                            {"url": "./assets/icon.png"},
                            {"url": "./assets/poster.png"},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            from build_optimized_media import _manifest_paths

            paths, icons = _manifest_paths(root, manifest)

            self.assertEqual([path.name for path in paths], ["poster.png"])
            self.assertEqual(icons, {"./assets/icon.png"})

    def test_reference_rewrite_handles_root_and_relative_urls_idempotently(self) -> None:
        source = '<img src="./assets/poster.png"><img src="../media/demo.gif">'
        replacements = {
            "assets/poster.png": "assets/poster.png.optimized.webp",
            "../media/demo.gif": "../media/demo.gif.optimized.webp",
        }

        updated, count = rewrite_text(source, replacements, optimize_dynamic_states=False)
        repeated, repeated_count = rewrite_text(updated, replacements, optimize_dynamic_states=False)

        self.assertEqual(count, 2)
        self.assertIn('./assets/poster.png.optimized.webp', updated)
        self.assertIn('../media/demo.gif.optimized.webp', updated)
        self.assertEqual(repeated, updated)
        self.assertEqual(repeated_count, 0)

    def test_dynamic_mascot_state_references_switch_only_when_enabled(self) -> None:
        source = 'states-v1/${selectedVariant}-pose-atlas.png states-v1/${mascotVariant}-${poseState}.png'

        updated, count = rewrite_text(source, {}, optimize_dynamic_states=True)
        unchanged, unchanged_count = rewrite_text(source, {}, optimize_dynamic_states=False)

        self.assertEqual(count, 2)
        self.assertIn('${selectedVariant}-pose-atlas.png.optimized.webp', updated)
        self.assertIn('${mascotVariant}-${poseState}.png.optimized.webp', updated)
        self.assertEqual(unchanged, source)
        self.assertEqual(unchanged_count, 0)

    def test_optimization_manifest_rejects_changed_source(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "assets/poster.png"
            source.parent.mkdir(parents=True)
            image = Image.new("RGBA", (64, 48), (0, 0, 0, 0))
            for y in range(8, 40):
                for x in range(10, 54):
                    image.putpixel((x, y), (x * 3, y * 5, (x + y) * 2, 255))
            image.save(source, format="PNG")
            result = optimize_file(source, apply=True)
            self.assertEqual(result.decision, "approved")

            manifest = root / "media-optimization-manifest.json"
            _write_manifest(root, [result], manifest)
            approved = load_approved_resources(root, manifest)
            self.assertEqual(len(approved), 1)

            source.write_bytes(b"changed" + b"0" * 300)
            with self.assertRaisesRegex(ValueError, "La fuente cambió"):
                load_approved_resources(root, manifest)


if __name__ == "__main__":
    unittest.main()
