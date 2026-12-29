"""Crea una guía propia y esquemática del peso muerto rumano con barra libre."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "data/rutinas_autocontenidas/medios_publicados/rutinas_autocontenidas/dia4_media_generated"
GIFS = ROOT / "data/rutinas_autocontenidas/medios_publicados/ejercicios-compartido/videos"
MANIFEST = ROOT / "data/rutinas_autocontenidas/evidencia/dia4_media_manifest.json"
SMITH_SOURCE = ROOT / "data/rutinas_autocontenidas/evidencia/workout-guide/smith-machine-romanian-deadlift"
SIZE = (540, 360)
BG = (246, 250, 251)
INK = (24, 43, 53)
TEAL = (25, 171, 164)
GOLD = (222, 165, 60)
SKIN = (151, 92, 62)
SHIRT = (18, 45, 62)
PANTS = (31, 41, 52)
BAR = (60, 73, 82)
PLATE = (27, 38, 47)


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def pose_points(hinge: float) -> dict[str, tuple[float, float]]:
    """Geometría lateral: la cadera retrocede y la rodilla mantiene flexión leve."""
    hip = (217 - 37 * hinge, 207 + 4 * hinge)
    shoulder = (205 + 47 * hinge, 145 + 5 * hinge)
    return {
        "hip": hip,
        "shoulder": shoulder,
        "head": (shoulder[0] + 4, shoulder[1] - 23),
        "knee": (217 - 17 * hinge, 250 + 6 * hinge),
        "ankle": (204, 299),
        "hand": (218 + hinge, 207 + 55 * hinge),
    }


def render_phase(hinge: float, label: str, *, smith: bool = False) -> Image.Image:
    """Renderiza una bisagra de cadera; con smith dibuja rieles y barra guiada."""
    scale = 2
    image = Image.new("RGB", (SIZE[0] * scale, SIZE[1] * scale), BG)
    draw = ImageDraw.Draw(image)
    def xy(point: tuple[float, float]) -> tuple[int, int]:
        return round(point[0] * scale), round(point[1] * scale)
    def line(points, fill, width):
        draw.line([xy(point) for point in points], fill=fill, width=width * scale, joint="curve")
    def ellipse(box, fill, outline=None, width=1):
        draw.ellipse(tuple(round(value * scale) for value in box), fill=fill, outline=outline, width=width * scale)

    draw.rounded_rectangle((20 * scale, 16 * scale, 520 * scale, 344 * scale), radius=20 * scale,
                           fill=(250, 252, 253), outline=(211, 226, 231), width=2 * scale)
    draw.text((38 * scale, 28 * scale), "PESO MUERTO RUMANO · SMITH" if smith else "PESO MUERTO RUMANO · BARRA LIBRE", font=_font(15 * scale), fill=INK)
    draw.text((38 * scale, 52 * scale), label, font=_font(12 * scale), fill=TEAL)
    # Perfil esquemático: la rodilla conserva una flexión leve mientras
    # la cadera retrocede y el tronco rota como una unidad.
    points = pose_points(hinge)
    hip, shoulder, head = points["hip"], points["shoulder"], points["head"]
    knee, ankle, hand = points["knee"], points["ankle"], points["hand"]
    bar_y = hand[1] + 1
    # Floor and bar path guide.
    line([(78, 317), (467, 317)], (183, 201, 207), 2)
    if smith:
        # Rieles verticales y travesaños por detrás del cuerpo; barra en trayectoria fija.
        line([(151, 88), (151, 319)], (120, 139, 149), 8)
        line([(307, 88), (307, 319)], (120, 139, 149), 8)
        line([(132, 89), (326, 89)], (75, 92, 103), 10)
        line([(132, 319), (326, 319)], (75, 92, 103), 10)
        line([(138, 276), (160, 276)], GOLD, 4)
        line([(298, 276), (320, 276)], GOLD, 4)
    line([hip, (hip[0] + 32, hip[1] - 2)], GOLD, 3)
    draw.polygon([xy((hip[0] + 32, hip[1] - 2)), xy((hip[0] + 23, hip[1] - 8)), xy((hip[0] + 24, hip[1] + 2))], fill=GOLD)
    # Legs: hip -> knee -> ankle; arms stay long and hands travel with the bar.
    line([hip, knee, ankle], PANTS, 25)
    line([(hip[0] + 3, hip[1] + 5), (knee[0] + 3, knee[1] + 2), (ankle[0] + 3, ankle[1] - 1)], (76, 89, 99), 4)
    line([ankle, (232, 305)], PANTS, 10)
    line([shoulder, (shoulder[0] + 5, (shoulder[1] + hand[1]) / 2), hand], SKIN, 11)
    line([(shoulder[0] - 1, shoulder[1] + 2), (shoulder[0] + 4, (shoulder[1] + hand[1]) / 2), (hand[0] - 2, hand[1])], INK, 2)
    # Shirt follows the torso; it tips forward with the hip hinge, never the lower back.
    torso = [shoulder, (shoulder[0] - 14, shoulder[1] + 4), (hip[0] + 3, hip[1] - 4), hip]
    line(torso, SHIRT, 26)
    line([shoulder, hip], (90, 133, 149), 2)
    # Head faces forward in profile; eye direction stays neutral instead of looking up.
    ellipse((head[0] - 12, head[1] - 15, head[0] + 12, head[1] + 15), SKIN, INK, 2)
    ellipse((head[0] + 5, head[1] - 2, head[0] + 8, head[1] + 1), INK)
    # Bar stays in front of the legs; the near hand visibly closes around it.
    line([(151, bar_y), (307, bar_y)], BAR, 8)
    for x in (151, 307):
        ellipse((x - 15, bar_y - 24, x + 15, bar_y + 24), PLATE, TEAL, 2)
    ellipse((hand[0] - 5, hand[1] - 5, hand[0] + 5, hand[1] + 5), SKIN, INK, 1)
    return image.resize(SIZE, Image.Resampling.LANCZOS)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict[str, object]:
    MEDIA.mkdir(parents=True, exist_ok=True)
    GIFS.mkdir(parents=True, exist_ok=True)
    start = MEDIA / "barbell-rdl-v1-start.jpg"
    final = MEDIA / "barbell-rdl-v1-final.jpg"
    reference = MEDIA / "barbell-rdl-v1-machine-reference.png"
    motion = GIFS / "barbell-rdl-v1.gif"
    render_phase(0, "INICIO · DE PIE · BARRA FRENTE A LOS MUSLOS").save(start, format="JPEG", quality=92, optimize=True)
    render_phase(1, "BISAGRA · RODILLAS SUAVES · ESPALDA NEUTRA").save(final, format="JPEG", quality=92, optimize=True)
    plate = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(plate)
    draw.rounded_rectangle((20, 16, 520, 344), radius=20, fill=(250, 252, 253), outline=(211, 226, 231), width=2)
    draw.text((38, 34), "IMPLEMENTO · BARRA LIBRE", font=_font(22), fill=INK)
    draw.text((38, 70), "Sin rieles ni máquina Smith", font=_font(16), fill=TEAL)
    draw.line((170, 203, 370, 203), fill=BAR, width=12)
    for x in (170, 370):
        draw.rounded_rectangle((x - 13, 157, x + 13, 249), radius=7, fill=PLATE, outline=TEAL, width=3)
    draw.rounded_rectangle((93, 278, 447, 318), radius=12, fill=(230, 244, 246), outline=(181, 219, 224), width=2)
    draw.text((119, 290), "BARRA + DISCOS · CARGA TOTAL", font=_font(15), fill=INK)
    plate.save(reference, format="PNG", optimize=True)
    # A 30 fps loop with meaningful lowering and return; the endpoints are steady.
    frames = []
    frame_count = 72
    for frame in range(frame_count):
        phase = frame / frame_count
        down_up = (1 - math.cos(phase * math.tau)) / 2
        frames.append(render_phase(down_up, "BAJA CONTROLADO · SUBE SIN TIRAR DE LA ESPALDA"))
    frames[0].save(motion, format="GIF", save_all=True, append_images=frames[1:], duration=33,
                   loop=0, optimize=True, disposal=2)
    encoded_frames = Image.open(motion).n_frames
    return {
        "repo_id": "barbell-rdl-v1", "title_es": "Peso muerto rumano con barra",
        "target": "glúteos e isquiosurales", "body_part": "upper legs",
        "secondary": ["cadena posterior", "bisagra de cadera"],
        "source_repo": "Gymratik · guía esquemática propia", "source_commit": "",
        "published": {
            "gif": str(motion.relative_to(ROOT)).replace("\\", "/"),
            "thumbnail": str(reference.relative_to(ROOT)).replace("\\", "/"),
            "start": str(start.relative_to(ROOT)).replace("\\", "/"),
            "final": str(final.relative_to(ROOT)).replace("\\", "/"),
            "machine_reference": str(reference.relative_to(ROOT)).replace("\\", "/"),
        },
        "sha256": {"source_gif": sha256(motion), "published_gif": sha256(motion),
                   "thumbnail": sha256(reference), "start": sha256(start), "final": sha256(final),
                   "machine_reference": sha256(reference)},
        "gif": {"width": SIZE[0], "height": SIZE[1], "frames": encoded_frames, "frame_duration_ms": 33},
        "visual_review": "SCHEMATIC_RENDERED_AND_FRAME_CHECK_REQUIRED",
        "rights_status": "ORIGINAL_LOCAL_ASSET", "equipment_identity_status": "FREE_BAR_AND_PLATES",
    }


def build_smith() -> dict[str, object]:
    """Compone una animación local desde poses verificadas de la Smith."""
    GIFS.mkdir(parents=True, exist_ok=True)
    frame_paths = {index: SMITH_SOURCE / f"frame-{index}.svg" for index in (1, 2, 3)}
    parsed = {}
    for index, path in frame_paths.items():
        root = ET.parse(path).getroot()
        paths = [child for child in root if child.tag == "{http://www.w3.org/2000/svg}path"]
        if root.attrib.get("viewBox") != "0 0 512 512" or len(paths) != 1:
            raise ValueError(f"La pose fuente {path.name} cambió de formato; revisión manual requerida")
        parsed[index] = paths[0]

    # La secuencia empieza de pie, recorre dos profundidades de bisagra y vuelve.
    pose_groups = []
    for index, class_name in ((3, "upright"), (1, "middle"), (2, "bottom")):
        path = parsed[index]
        fill_rule = path.attrib.get("fill-rule", "nonzero")
        pose_groups.append(
            f'<g class="pose {class_name}" opacity="0" fill="#f4fbff" fill-rule="{fill_rule}">'
            f'<path d="{path.attrib["d"]}"/></g>'
        )
    legacy_motion = GIFS / "smith-rdl-v2.svg"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512" role="img" aria-labelledby="title description">
<title id="title">Peso muerto rumano en máquina Smith</title>
<desc id="description">Secuencia de tres posiciones: de pie, bisagra intermedia y descenso controlado con barra guiada.</desc>
<style>
.pose{{animation-duration:2.4s;animation-iteration-count:infinite;animation-timing-function:steps(1,end)}}
.upright{{opacity:1;animation-name:upright}}
.middle{{animation-name:middle}}
.bottom{{animation-name:bottom}}
@keyframes upright{{0%,15.99%,84%,100%{{opacity:1}}16%,83.99%{{opacity:0}}}}
@keyframes middle{{0%,16%,34%,66%,84%,100%{{opacity:0}}16.01%,33.99%,66.01%,83.99%{{opacity:1}}}}
@keyframes bottom{{0%,33.99%,66%,100%{{opacity:0}}34%,65.99%{{opacity:1}}}}
@media(prefers-reduced-motion:reduce){{.pose{{animation:none!important}}.upright{{opacity:1!important}}.middle,.bottom{{opacity:0!important}}}}
</style>
<rect width="512" height="512" rx="18" fill="#071923"/>
{"".join(pose_groups)}
</svg>
'''
    legacy_motion.write_text(svg, encoding="utf-8", newline="\n")
    motion = GIFS / "smith-rdl-3d-v2-50fps.gif"
    if not motion.is_file():
        raise FileNotFoundError(f"Falta el render 3D que usa la rutina: {motion}")
    render_review_path = ROOT / "prototypes/smith-rdl/artifacts/v12-p80-rail12-preserved-repro-v1/animation-reference-50fps-v1-azimuth315/animation-review.json"
    render_review = json.loads(render_review_path.read_text(encoding="utf-8"))
    reviewed_gif = render_review_path.parent / str(render_review.get("gif", ""))
    if not reviewed_gif.is_file() or sha256(reviewed_gif) != sha256(motion):
        raise ValueError("El GIF candidato Smith no coincide con el render revisado a 50 fps.")
    start = frame_paths[3]
    final = frame_paths[2]
    reference = frame_paths[3]
    frame_hashes = {f"source_frame_{index}": sha256(path) for index, path in frame_paths.items()}
    return {
        "repo_id": "smith-rdl-v2", "title_es": "Peso muerto rumano en Smith",
        "target": "glúteos e isquiosurales", "body_part": "upper legs",
        "secondary": ["cadena posterior", "bisagra de cadera"],
        "source_repo": "Render local Gymratik; referencias estáticas de Bryl Lim · Workout Guide", "source_commit": "",
        "source_url": "https://bryllim.github.io/workout-guide/exercises/smith-machine-romanian-deadlift/",
        "license": "Véase animation_license y el aviso de atribución del arte de ejercicios.",
        "attribution": "Render local de Gymratik; las referencias estáticas son de Bryl Lim. Las superficies musculares derivan de Écorché.",
        "animation_license": "CC BY-SA 4.0 para las superficies musculares Écorché derivadas; los demás componentes conservan sus licencias de origen documentadas.",
        "published": {"animation": str(legacy_motion.relative_to(ROOT)).replace("\\", "/"),
                      "candidate_animation": str(motion.relative_to(ROOT)).replace("\\", "/"),
                      "thumbnail": str(reference.relative_to(ROOT)).replace("\\", "/"),
                      "start": str(start.relative_to(ROOT)).replace("\\", "/"),
                      "final": str(final.relative_to(ROOT)).replace("\\", "/"),
                      "machine_reference": str(reference.relative_to(ROOT)).replace("\\", "/")},
        "sha256": {"published_animation": sha256(legacy_motion), "candidate_animation": sha256(motion), "thumbnail": sha256(reference),
                   "start": sha256(start), "final": sha256(final), "machine_reference": sha256(reference),
                   **frame_hashes},
        "animation": {"format": "svg", "width": 512, "height": 512, "poses": 3, "motion": "CSS keyframes"},
        "candidate_animation": {"format": "gif", "width": 540, "height": 360, "frames": render_review["rendered_frame_count"], "fps": render_review["output_fps"], "duration_ms": render_review["gif_duration_ms"], "palette_colors": render_review["gif_palette_colors"], "active": False},
        "candidate_render_provenance": {
            "status": "INACTIVE_CANDIDATE; " + render_review["status"],
            "engine": render_review["engine"],
            "source_model_sha256": render_review["model_sha256"],
            "source_trace_sha256": render_review["trace_sha256"],
            "source_sample_rate_hz": render_review["source_sample_rate_hz"],
            "source_pose_count": render_review["source_pose_count"],
            "candidate_review": str(render_review_path.relative_to(ROOT)).replace("\\", "/"),
            "limitations": render_review["limitations"]
        },
        "visual_review": "INACTIVE_CANDIDATE; prior visual review is qualitative only; not biomechanically validated",
        "rights_status": "MIXED_SOURCE_LICENSES_DOCUMENTED",
        "equipment_identity_status": "GENERIC_SMITH_MACHINE_PATTERN"}


def main() -> None:
    entry = build()
    smith_entry = build_smith()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["entries"] = [
        row for row in manifest["entries"]
        if row.get("repo_id") not in {"0578-GUT8I22", "barbell-rdl-v1", "smith-rdl-v2"}
    ]
    manifest["entries"].extend([entry, smith_entry])
    manifest["equipment_note"] = "La rutina v2 prioriza máquinas; la bisagra de cadera se hace en Smith. La carga efectiva depende del contrapeso del modelo instalado y no se infiere de esta guía genérica."
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"RDL_MEDIA_OK free_bar_frames={entry['gif']['frames']} smith_animation={smith_entry['animation']['format']} smith_frames={smith_entry['animation'].get('frames', smith_entry['animation'].get('poses', 0))} output={smith_entry['published']['animation']}")


if __name__ == "__main__":
    main()
