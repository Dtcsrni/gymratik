"""Small readers for metadata stored in animated WebP RIFF chunks."""

from __future__ import annotations

import struct
from pathlib import Path


def read_webp_frame_durations(path: Path) -> list[int]:
    """Return ANMF frame durations in milliseconds, independent of Pillow's reader API."""
    data = path.read_bytes()
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError(f"No es un contenedor WebP RIFF válido: {path}")

    riff_end = struct.unpack_from("<I", data, 4)[0] + 8
    if riff_end != len(data):
        raise ValueError(f"El tamaño RIFF no coincide con el archivo: {path}")

    durations: list[int] = []
    offset = 12
    while offset < riff_end:
        if offset + 8 > riff_end:
            raise ValueError(f"Chunk WebP incompleto en byte {offset}: {path}")
        chunk_type = data[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", data, offset + 4)[0]
        payload_start = offset + 8
        payload_end = payload_start + chunk_size
        padded_end = payload_end + (chunk_size & 1)
        if payload_end > riff_end or padded_end > riff_end:
            raise ValueError(f"Chunk WebP fuera del contenedor en byte {offset}: {path}")

        if chunk_type == b"ANMF":
            if chunk_size < 16:
                raise ValueError(f"Chunk ANMF demasiado corto en byte {offset}: {path}")
            durations.append(int.from_bytes(data[payload_start + 12 : payload_start + 15], "little"))
        offset = padded_end

    if not durations:
        raise ValueError(f"El WebP no contiene cuadros animados: {path}")
    return durations
