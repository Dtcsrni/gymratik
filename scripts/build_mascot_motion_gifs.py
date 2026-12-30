#!/usr/bin/env python3
"""Compila loops GIF generales y secuencias WebP animadas por actividad."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "data" / "profile" / "mascot-motion"
SOURCE_DIR = ASSET_DIR / "sources"
ACTIVITY_SEQUENCE_DIR = SOURCE_DIR / "activity-sequences"
OUTPUT_SIZE = 128
FPS = 50
FRAME_MS = 20
GRID_COLUMNS = 4
GRID_ROWS = 3
INTERPOLATION_STEPS = 6
VARIANTS = ("female", "male", "neutral")
STATES = ("exercise", "rest")
ACTIVITY_POSES = {
    "start": "idle",
    "ready": "ready",
    "preparing": "preparing",
    "approximation": "warmup",
    "strength": "strength",
    "cardio": "cardio",
    "mobility": "mobility",
    "rest": "rest",
    "celebration": "approval",
}
ACTIVITY_TRANSITION_STEPS = 10


def crop_frames(sheet_path: Path) -> list[Image.Image]:
    sheet = Image.open(sheet_path).convert("RGBA")
    width, height = sheet.size
    if width % GRID_COLUMNS or height % GRID_ROWS:
        raise ValueError(f"La hoja no tiene una cuadrícula 4×3 exacta: {sheet_path}")
    cell_width, cell_height = width // GRID_COLUMNS, height // GRID_ROWS
    if cell_width != cell_height:
        raise ValueError(f"Los cuadros no son cuadrados: {sheet_path} ({cell_width}×{cell_height})")
    frames = []
    for row in range(GRID_ROWS):
        for column in range(GRID_COLUMNS):
            frame = sheet.crop((column * cell_width, row * cell_height, (column + 1) * cell_width, (row + 1) * cell_height))
            alpha = frame.getchannel("A")
            bounds = alpha.point(lambda value: 255 if value > 8 else 0).getbbox()
            if not bounds:
                raise ValueError(f"Cuadro transparente/vacío: {sheet_path}, fila {row + 1}, columna {column + 1}")
            # Mantiene el marco cuadrado común y recentra por celda para evitar saltos.
            frame = frame.resize((OUTPUT_SIZE, OUTPUT_SIZE), Image.Resampling.LANCZOS)
            frames.append(frame)
    return frames


def _flow_intermediates(first: Image.Image, second: Image.Image, steps: int = INTERPOLATION_STEPS) -> list[Image.Image]:
    a = np.asarray(first.convert("RGBA"), dtype=np.float32) / 255.0
    b = np.asarray(second.convert("RGBA"), dtype=np.float32) / 255.0
    background = np.array([12.0, 34.0, 49.0], dtype=np.float32)

    def visible_rgb(rgba: np.ndarray) -> np.ndarray:
        alpha = rgba[:, :, 3:4]
        return rgba[:, :, :3] * alpha + background * (1.0 - alpha)

    gray_a = cv2.cvtColor(visible_rgb(a).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    gray_b = cv2.cvtColor(visible_rgb(b).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    flow_ab = cv2.calcOpticalFlowFarneback(gray_a, gray_b, None, 0.5, 3, 17, 3, 5, 1.1, 0)
    flow_ba = cv2.calcOpticalFlowFarneback(gray_b, gray_a, None, 0.5, 3, 17, 3, 5, 1.1, 0)
    height, width = gray_a.shape
    grid_x, grid_y = np.meshgrid(np.arange(width, dtype=np.float32), np.arange(height, dtype=np.float32))
    intermediates = []
    for step in range(1, steps):
        amount = step / steps
        map_a = np.stack((grid_x - flow_ab[:, :, 0] * amount, grid_y - flow_ab[:, :, 1] * amount), axis=-1)
        map_b = np.stack((grid_x - flow_ba[:, :, 0] * (1 - amount), grid_y - flow_ba[:, :, 1] * (1 - amount)), axis=-1)
        warped_a = cv2.remap(a, map_a, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        warped_b = cv2.remap(b, map_b, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        alpha_a, alpha_b = warped_a[:, :, 3:4], warped_b[:, :, 3:4]
        alpha = alpha_a * (1 - amount) + alpha_b * amount
        premultiplied = warped_a[:, :, :3] * alpha_a * (1 - amount) + warped_b[:, :, :3] * alpha_b * amount
        rgb = np.divide(premultiplied, alpha, out=np.zeros_like(premultiplied), where=alpha > 1e-4)
        rgba = np.concatenate((rgb, alpha), axis=2)
        intermediates.append(Image.fromarray(np.uint8(np.clip(rgba * 255.0, 0, 255)), "RGBA"))
    return intermediates


def smooth_loop(keyframes: list[Image.Image]) -> list[Image.Image]:
    # La hoja contiene una vuelta; invertirla antes de cerrar evita el salto final.
    cycle = keyframes + keyframes[-2:0:-1]
    result: list[Image.Image] = []
    for index, frame in enumerate(cycle):
        next_frame = cycle[(index + 1) % len(cycle)]
        result.append(frame)
        result.extend(_flow_intermediates(frame, next_frame))
    return result


def quantize_frames(
    frames: list[Image.Image], dither: Image.Dither = Image.Dither.FLOYDSTEINBERG
) -> list[Image.Image]:
    palette_sample = Image.new("RGB", (OUTPUT_SIZE, OUTPUT_SIZE * len(frames)), (12, 34, 49))
    for index, frame in enumerate(frames):
        background = Image.new("RGBA", frame.size, (12, 34, 49, 255))
        background.alpha_composite(frame)
        palette_sample.paste(background.convert("RGB"), (0, index * OUTPUT_SIZE))
    palette = palette_sample.quantize(colors=255, method=Image.Quantize.FASTOCTREE)
    palette_data = palette.getpalette()[: 255 * 3] + [0, 0, 0]
    palette.putpalette(palette_data)

    result = []
    for frame in frames:
        indexed = frame.convert("RGB").quantize(palette=palette, dither=dither)
        transparent = frame.getchannel("A").point(lambda value: 255 if value < 128 else 0)
        indexed.paste(255, mask=transparent)
        indexed.putpalette(palette_data)
        indexed.info["transparency"] = 255
        result.append(indexed)
    return result


def build_one(variant: str, state: str) -> dict[str, object]:
    source_path = SOURCE_DIR / f"{variant}-{state}.webp"
    if not source_path.is_file():
        raise FileNotFoundError(f"Falta la hoja de cuadros: {source_path}")
    keyframes = crop_frames(source_path)
    animated = quantize_frames(smooth_loop(keyframes))
    gif_path = ASSET_DIR / f"{variant}-{state}-50fps.gif"
    animated[0].save(
        gif_path,
        format="GIF",
        save_all=True,
        append_images=animated[1:],
        duration=FRAME_MS,
        loop=0,
        transparency=255,
        disposal=2,
        optimize=False,
    )
    still_path = ASSET_DIR / f"{variant}-{state}-still.webp"
    keyframes[0].save(still_path, format="WEBP", quality=88, method=6)
    return {
        "variant": variant,
        "state": state,
        "gif": gif_path.relative_to(ROOT).as_posix(),
        "still": still_path.relative_to(ROOT).as_posix(),
        "width": OUTPUT_SIZE,
        "height": OUTPUT_SIZE,
        "fps": FPS,
        "frames": len(animated),
        "frameDurationMs": FRAME_MS,
        "gifBytes": gif_path.stat().st_size,
        "sha256": hashlib.sha256(gif_path.read_bytes()).hexdigest(),
        "source": source_path.relative_to(ROOT).as_posix(),
    }


def neutral_activity_pose(pose: str) -> Image.Image:
    """Pair the matching female and male activity poses without distorting them."""
    canvas = Image.new("RGBA", (OUTPUT_SIZE, OUTPUT_SIZE), (0, 0, 0, 0))
    target_height = 112
    for variant, x in (("female", 3), ("male", 65)):
        path = ASSET_DIR / "states-v1" / f"{variant}-{pose}.png"
        if not path.is_file():
            raise FileNotFoundError(f"Falta la pose de actividad: {path}")
        with Image.open(path) as source:
            character = source.convert("RGBA")
        bounds = character.getchannel("A").getbbox()
        if not bounds:
            raise ValueError(f"Pose de mascota vacía: {path}")
        character = character.crop(bounds)
        character.thumbnail((60, target_height), Image.Resampling.LANCZOS)
        canvas.alpha_composite(character, (x + (60 - character.width) // 2, OUTPUT_SIZE - character.height - 4))
    return canvas


def crop_activity_sheet(path: Path) -> list[Image.Image]:
    """Read twelve authored animation drawings from a 4x3 sprite sheet."""
    with Image.open(path) as source:
        sheet = source.convert("RGBA")
    width, height = sheet.size
    if width < 4 or height < 3:
        raise ValueError(f"La secuencia debe tener una cuadrícula 4x3: {path}")
    return [
        sheet.crop((round(column * width / 4), round(row * height / 3), round((column + 1) * width / 4), round((row + 1) * height / 3)))
        for row in range(3)
        for column in range(4)
    ]


def _remove_generated_checkerboard(frame: Image.Image) -> Image.Image:
    """Remove only edge-connected neutral checker pixels from imperfect alpha exports."""
    rgba = np.asarray(frame.convert("RGBA")).copy()
    alpha = rgba[:, :, 3]
    rgb = rgba[:, :, :3].astype(np.int16)
    neutral = (rgb.max(axis=2) - rgb.min(axis=2) < 28) & (rgb.mean(axis=2) > 145)
    height, width = neutral.shape
    labels_count, labels = cv2.connectedComponents(neutral.astype(np.uint8), connectivity=8)
    edge_labels = np.unique(np.concatenate((labels[0], labels[-1], labels[:, 0], labels[:, -1])))
    edge_labels = edge_labels[(edge_labels != 0) & (edge_labels < labels_count)]
    # Grid borders can cover all four corners. Remove every neutral component
    # touching any cell edge while preserving isolated clothing highlights.
    reachable = np.isin(labels, edge_labels)
    if reachable.any():
        alpha[reachable] = 0
    alpha[alpha < 16] = 0
    rgba[:, :, 3] = alpha
    return Image.fromarray(rgba, "RGBA")


def split_activity_keyframes(sheet: list[Image.Image], variant: str) -> list[Image.Image]:
    """Extract one mascot consistently from each authored paired frame."""
    half_width = sheet[0].width // 2
    offset = 0 if variant == "female" else half_width
    character_cells = [
        _remove_generated_checkerboard(cell.crop((offset, 0, offset + half_width, cell.height)))
        for cell in sheet
    ]
    boxes = [
        frame.getchannel("A").point(lambda value: 255 if value > 24 else 0).getbbox()
        for frame in character_cells
    ]
    if any(box is None for box in boxes):
        raise ValueError(f"La secuencia no contiene seis poses visibles para {variant}")
    left = min(box[0] for box in boxes if box)
    top = min(box[1] for box in boxes if box)
    right = max(box[2] for box in boxes if box)
    bottom = max(box[3] for box in boxes if box)
    common = (left, top, right, bottom)
    target_box = (60, 116) if variant == "neutral" else (116, 120)
    scale = min(target_box[0] / (right - left), target_box[1] / (bottom - top))
    fitted = []
    for frame in character_cells:
        crop = frame.crop(common)
        size = (max(1, round(crop.width * scale)), max(1, round(crop.height * scale)))
        character = crop.resize(size, Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (OUTPUT_SIZE, OUTPUT_SIZE), (0, 0, 0, 0))
        x = (OUTPUT_SIZE - character.width) // 2
        y = OUTPUT_SIZE - character.height - 2
        canvas.alpha_composite(character, (x, y))
        fitted.append(canvas)
    return fitted


def pair_activity_keyframes(female: list[Image.Image], male: list[Image.Image]) -> list[Image.Image]:
    def union_bounds(frames: list[Image.Image]) -> tuple[int, int, int, int]:
        boxes = [frame.getchannel("A").point(lambda value: 255 if value > 24 else 0).getbbox() for frame in frames]
        valid = [box for box in boxes if box]
        return min(box[0] for box in valid), min(box[1] for box in valid), max(box[2] for box in valid), max(box[3] for box in valid)

    female_bounds, male_bounds = union_bounds(female), union_bounds(male)

    def fit(frame: Image.Image, bounds: tuple[int, int, int, int], x: int) -> tuple[Image.Image, tuple[int, int]]:
        crop = frame.crop(bounds)
        scale = min(58 / crop.width, 116 / crop.height)
        size = (max(1, round(crop.width * scale)), max(1, round(crop.height * scale)))
        return crop.resize(size, Image.Resampling.LANCZOS), (x + (60 - size[0]) // 2, OUTPUT_SIZE - size[1] - 2)

    paired = []
    for female_frame, male_frame in zip(female, male, strict=True):
        canvas = Image.new("RGBA", (OUTPUT_SIZE, OUTPUT_SIZE), (0, 0, 0, 0))
        female_character, female_position = fit(female_frame, female_bounds, 3)
        male_character, male_position = fit(male_frame, male_bounds, 65)
        canvas.alpha_composite(female_character, female_position)
        canvas.alpha_composite(male_character, male_position)
        paired.append(canvas)
    return paired


def activity_motion_frames(keyframes: list[Image.Image], *, ping_pong: bool = False) -> list[Image.Image]:
    """Interpolate twelve authored poses into a detailed 50 fps loop."""
    if len(keyframes) != 12:
        raise ValueError(f"Se requieren doce poses originales por actividad, se recibieron {len(keyframes)}")
    cycle = keyframes + keyframes[-2:0:-1] if ping_pong else keyframes
    frames: list[Image.Image] = []
    for index, frame in enumerate(cycle):
        next_frame = cycle[(index + 1) % len(cycle)]
        frames.append(frame)
        frames.extend(_flow_intermediates(frame, next_frame, ACTIVITY_TRANSITION_STEPS))
    expected = len(cycle) * ACTIVITY_TRANSITION_STEPS
    if len(frames) != expected:
        raise AssertionError(f"El ciclo debe conservar {expected} cuadros a 50 fps: {len(frames)}")
    return frames


def build_activity_one(variant: str, activity: str, pose: str) -> dict[str, object]:
    source_sheet = ACTIVITY_SEQUENCE_DIR / f"{activity}.png"
    if not source_sheet.is_file():
        raise FileNotFoundError(f"Falta la secuencia de poses dibujadas: {source_sheet}")
    sheet_frames = crop_activity_sheet(source_sheet)
    if variant == "neutral":
        keyframes = pair_activity_keyframes(split_activity_keyframes(sheet_frames, "female"), split_activity_keyframes(sheet_frames, "male"))
    else:
        keyframes = split_activity_keyframes(sheet_frames, variant)
    frames = [
        frame.convert("RGBA")
        for frame in quantize_frames(activity_motion_frames(keyframes, ping_pong=activity == "start"), dither=Image.Dither.NONE)
    ]
    webp_path = ASSET_DIR / f"{variant}-activity-{activity}-50fps.webp"
    frames[0].save(
        webp_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
        quality=90,
        method=2,
        lossless=False,
    )
    return {
        "variant": variant,
        "activity": activity,
        "pose": pose,
        "webp": webp_path.relative_to(ROOT).as_posix(),
        "format": "animated-webp",
        "sourceSheet": source_sheet.relative_to(ROOT).as_posix(),
        "sourceDrawings": 12,
        "width": OUTPUT_SIZE,
        "height": OUTPUT_SIZE,
        "fps": FPS,
        "frames": len(frames),
        "frameDurationMs": FRAME_MS,
        "loopDurationMs": len(frames) * FRAME_MS,
        "webpBytes": webp_path.stat().st_size,
        "quality": 90,
        "method": 2,
        "sha256": hashlib.sha256(webp_path.read_bytes()).hexdigest(),
        "source": source_sheet.relative_to(ROOT).as_posix(),
    }


def main() -> None:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    records = [build_one(variant, state) for variant in VARIANTS for state in STATES]
    activity_records = [
        build_activity_one(variant, activity, pose)
        for variant in VARIANTS
        for activity, pose in ACTIVITY_POSES.items()
    ]
    manifest = {
        "schemaVersion": 1,
        "description": "Mascotas Gymratik locales: seis loops generales y 27 animaciones por actividad; cada actividad usa doce dibujos secuenciales, interpolados a 50 fps en ciclos de 2.4 s, con inicio reversible a 4.4 s para cerrar el movimiento sin salto. Los PNG de pose son fallback con movimiento reducido o pestaña oculta.",
        "defaultVariant": "neutral",
        "minimumFps": FPS,
        "records": records,
        "activityRecords": activity_records,
        "activityToPose": ACTIVITY_POSES,
    }
    manifest_path = ASSET_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total_bytes = sum(int(record["gifBytes"]) for record in records)
    total_activity_bytes = sum(int(record["webpBytes"]) for record in activity_records)
    print(f"MASCOT_MOTION_OK variants={len(VARIANTS)} base_states={len(STATES)} activities={len(ACTIVITY_POSES)} fps={FPS} base_gifs={len(records)} activity_webp={len(activity_records)} total_bytes={total_bytes + total_activity_bytes}")


if __name__ == "__main__":
    main()
