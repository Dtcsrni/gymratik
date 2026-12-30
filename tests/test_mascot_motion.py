from __future__ import annotations

import hashlib
import json
import struct
import unittest
from pathlib import Path

from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "profile" / "mascot-motion" / "manifest.json"


def _gif_frames_and_delays(data: bytes) -> tuple[int, list[int]]:
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("cabecera GIF inválida")
    if struct.unpack_from("<HH", data, 6) != (128, 128):
        raise ValueError("dimensiones GIF distintas a 128x128")
    packed = data[10]
    offset = 13 + (3 * (2 ** ((packed & 0x07) + 1)) if packed & 0x80 else 0)
    delays: list[int] = []

    def skip_sub_blocks(index: int) -> int:
        while True:
            length = data[index]
            index += 1
            if length == 0:
                return index
            index += length

    while offset < len(data):
        marker = data[offset]
        offset += 1
        if marker == 0x3B:
            break
        if marker == 0x21:
            label = data[offset]
            offset += 1
            if label == 0xF9:
                block_length = data[offset]
                if block_length != 4:
                    raise ValueError("bloque de control GIF inválido")
                delays.append(struct.unpack_from("<H", data, offset + 2)[0])
            offset = skip_sub_blocks(offset)
            continue
        if marker != 0x2C:
            raise ValueError(f"bloque GIF inesperado: {marker:#x}")
        image_packed = data[offset + 8]
        offset += 9
        if image_packed & 0x80:
            offset += 3 * (2 ** ((image_packed & 0x07) + 1))
        offset += 1  # LZW minimum code size
        offset = skip_sub_blocks(offset)
    return len(delays), delays


def _webp_frames_and_durations(data: bytes) -> tuple[int, list[int]]:
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError("cabecera WebP inválida")
    offset = 12
    durations: list[int] = []
    while offset + 8 <= len(data):
        chunk_type = data[offset:offset + 4]
        chunk_size = struct.unpack_from("<I", data, offset + 4)[0]
        payload_start = offset + 8
        payload_end = payload_start + chunk_size
        if payload_end > len(data):
            raise ValueError("chunk WebP truncado")
        if chunk_type == b"ANMF":
            if chunk_size < 16:
                raise ValueError("cuadro animado WebP demasiado corto")
            durations.append(int.from_bytes(data[payload_start + 12:payload_start + 15], "little"))
        offset = payload_end + (chunk_size & 1)
    return len(durations), durations


class MascotMotionAssetTests(unittest.TestCase):
    def test_motion_files_match_manifest_dimensions_hash_and_frame_rate(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        records = manifest["records"]
        self.assertEqual(manifest["minimumFps"], 50)
        self.assertEqual(len(records), 6)
        self.assertEqual({item["variant"] for item in records}, {"female", "male", "neutral"})
        self.assertEqual({item["state"] for item in records}, {"exercise", "rest"})
        for record in records:
            with self.subTest(gif=record["gif"]):
                gif_path = ROOT / record["gif"]
                still_path = ROOT / record["still"]
                gif = gif_path.read_bytes()
                still = still_path.read_bytes()
                self.assertEqual(gif_path.stat().st_size, record["gifBytes"])
                self.assertEqual(hashlib.sha256(gif).hexdigest(), record["sha256"])
                self.assertEqual(gif[:4], b"GIF8")
                self.assertEqual(struct.unpack_from("<HH", gif, 6), (128, 128))
                self.assertEqual(still[:4], b"RIFF")
                self.assertEqual(still[8:12], b"WEBP")
                self.assertEqual(int.from_bytes(still[24:27], "little") + 1, 128)
                self.assertEqual(int.from_bytes(still[27:30], "little") + 1, 128)
                frames, delays_cs = _gif_frames_and_delays(gif)
                self.assertEqual(frames, record["frames"])
                self.assertEqual(len(delays_cs), frames)
                self.assertTrue(all(delay_cs == 2 for delay_cs in delays_cs))
                self.assertEqual(record["fps"], 50)
                self.assertEqual(record["frameDurationMs"], 20)
                self.assertEqual(record["frames"], 132)

    def test_every_mascot_variant_has_a_50fps_loop_for_each_activity(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        records = manifest["activityRecords"]
        activity_to_pose = manifest["activityToPose"]
        expected = {
            (variant, activity)
            for variant in ("female", "male", "neutral")
            for activity in (
                "start", "ready", "preparing", "approximation", "strength",
                "cardio", "mobility", "rest", "celebration",
            )
        }
        self.assertEqual(len(records), 27)
        self.assertEqual({(item["variant"], item["activity"]) for item in records}, expected)
        self.assertEqual(set(activity_to_pose), {activity for _, activity in expected})
        for record in records:
            with self.subTest(variant=record["variant"], activity=record["activity"]):
                self.assertEqual(record["pose"], activity_to_pose[record["activity"]])
                self.assertEqual(record["fps"], 50)
                self.assertEqual(record["frameDurationMs"], 20)
                expected_frames = 220 if record["activity"] == "start" else 120
                self.assertEqual(record["frames"], expected_frames)
                self.assertEqual(record["loopDurationMs"], expected_frames * 20)
                self.assertEqual(record["format"], "animated-webp")
                webp_path = ROOT / record["webp"]
                source_sheet = ROOT / record["sourceSheet"]
                self.assertTrue(source_sheet.is_file())
                self.assertEqual(record["sourceDrawings"], 12)
                with Image.open(source_sheet) as sheet:
                    width, height = sheet.size
                    cells = [sheet.crop((round(column * width / 4), round(row * height / 3), round((column + 1) * width / 4), round((row + 1) * height / 3))) for row in range(3) for column in range(4)]
                    distinct = {cell.convert("RGB").tobytes() for cell in cells}
                    self.assertGreaterEqual(len(distinct), 10)
                webp = webp_path.read_bytes()
                self.assertEqual(webp_path.stat().st_size, record["webpBytes"])
                self.assertEqual(hashlib.sha256(webp).hexdigest(), record["sha256"])
                frames, durations = _webp_frames_and_durations(webp)
                self.assertEqual(frames, expected_frames)
                self.assertTrue(all(duration == 20 for duration in durations))
                with Image.open(webp_path) as animation:
                    self.assertEqual(animation.format, "WEBP")
                    self.assertEqual(animation.n_frames, expected_frames)
                    animation.seek(0)
                    first_frame = animation.convert("RGBA")
                    animation.seek(30)
                    midpoint = animation.convert("RGBA")
                    self.assertIsNotNone(ImageChops.difference(first_frame, midpoint).getbbox())


if __name__ == "__main__":
    unittest.main()
