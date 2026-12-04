"""Genera el módulo local de frases que consume la rutina autocontenida."""

from pathlib import Path
import json


root = Path(__file__).resolve().parents[1]
target = root / "data" / "rutinas_autocontenidas" / "frases_fitness" / "fitness_quotes.js"
MAX_QUOTE_LENGTH = 220
EDITORIAL_QUOTES = (
    "Una repetición controlada vale más que una repetición hecha con prisa.",
    "La técnica se mantiene también cuando aumenta la carga.",
    "Registra cada serie: el progreso se construye con constancia.",
    "Entrena con intención y descansa para volver a rendir.",
    "No persigas el peso de otra persona; construye tu siguiente paso.",
    "Hoy no hace falta un récord: hace falta una serie bien hecha.",
    "Controla la bajada. Gana cada centímetro del recorrido.",
    "Aumenta la carga solo cuando puedas repetir la técnica.",
    "El descanso también forma parte de tu entrenamiento.",
    "La fuerza se construye con esfuerzo y ejecución consistente.",
    "Calidad en cada repetición; progreso sesión tras sesión.",
    "Una carga adecuada te reta sin obligarte a compensar.",
    "Vuelve a intentarlo con control, no con impulso.",
    "Tu mejor referencia es tu propio registro.",
    "La siguiente repetición empieza con una buena postura.",
    "Entrena fuerte. Muévete con control.",
    "La paciencia también cuenta entre una sesión y otra.",
    "Una serie a la vez, con atención en cada movimiento.",
    "Técnica sólida hoy; progreso sostenible mañana.",
    "No tienes que impresionar a nadie: completa bien tu serie.",
    "Respeta el recorrido y deja que la fuerza se acumule.",
    "Cada entrenamiento suma cuando cuidas la ejecución.",
    "La constancia pesa más que la prisa.",
    "Haz que cada serie tenga un propósito.",
)
BODYBUILDER_QUOTES = (
    {
        "quoteOriginal": "Don't wait for motivation to find you; go find it today.",
        "quoteEs": "No esperes a que llegue la motivación; ve a buscarla hoy.",
        "author": "Arnold Schwarzenegger",
        "authorContext": "Motivación y constancia · traducción al español",
        "sourceUrl": "https://www.schwarzenegger.com/index.php/fitness/post/the-spark",
    },
    {
        "quoteOriginal": "Bodybuilding is about quality, not quantity.",
        "quoteEs": "En el culturismo, importa la calidad, no la cantidad.",
        "author": "Ronnie Coleman",
        "authorContext": "Calidad de las repeticiones · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/how-many-reps/",
    },
    {
        "quoteOriginal": "You can’t rush it. Building a great physique takes time—years, not months.",
        "quoteEs": "No puedes apresurarlo. Construir un gran físico lleva años, no meses.",
        "author": "Lee Haney",
        "authorContext": "Progreso y paciencia · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/you-cant-rush-great-physique/",
    },
    {
        "quoteOriginal": "I combined that information with my own training experience and listened to my body.",
        "quoteEs": "Combiné esa información con mi experiencia de entrenamiento y escuché a mi cuerpo.",
        "author": "Dorian Yates",
        "authorContext": "Experiencia y autorregulación · traducción al español",
        "sourceUrl": "https://www.fitness.ee/en/dorian-yates-interview/",
    },
    {
        "quoteOriginal": "Pain is sort of a messenger to tell you when to stop, how much you should do.",
        "quoteEs": "El dolor es una señal que te indica cuándo parar y cuánto hacer.",
        "author": "Frank Zane",
        "authorContext": "Escucha al cuerpo · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-tips/frank-zanes-tips-for-reaching-your-physique-goals/",
    },
    {
        "quoteOriginal": "Perfect practice makes perfect.",
        "quoteEs": "La práctica perfecta conduce a la perfección.",
        "author": "Phil Heath",
        "authorContext": "Técnica de ejecución · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/phil-heath-proper-technique-and-back-training/",
    },
    {
        "quoteOriginal": "When you narrow your focus, you go farther.",
        "quoteEs": "Cuando concentras más el enfoque, llegas más lejos.",
        "author": "Chris Bumstead",
        "authorContext": "Enfoque y objetivos · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/flex-news/chris-bumsteads-laser-focus-strategy-behind-a-classic-physique-dynasty/",
    },
)
ARNOLD_PORTRAIT = "retratos/arnold-schwarzenegger-eu-2026.jpg"
ARNOLD_PHOTO_SOURCE = "https://commons.wikimedia.org/wiki/File:Arnold_Schwarzenegger_in_2026.jpg"
ARNOLD_PHOTO_CREDIT = "Alex Halada / Unión Europea, 2026 · CC BY 4.0"


def compact_payload() -> dict:
    """Build a small Spanish catalog of original and sourced bodybuilder quotes."""
    if len(BODYBUILDER_QUOTES) < 6 or len({item["author"] for item in BODYBUILDER_QUOTES}) < 6:
        raise ValueError("La selección debe cubrir al menos seis culturistas distintos")
    selected = [
        {
            "author": "Gymratik",
            "quoteEs": quote,
            "authorContext": "Entrenamiento de fuerza · mensaje original",
            "quoteType": "original",
        }
        for quote in EDITORIAL_QUOTES
    ]
    if any(not quote or len(quote) > MAX_QUOTE_LENGTH for quote in EDITORIAL_QUOTES):
        raise ValueError("Cada frase editorial debe ser no vacía y caber en el espacio de la tarjeta")

    for item in BODYBUILDER_QUOTES:
        if not item.get("quoteOriginal") or not item.get("quoteEs") or len(item["quoteEs"]) > MAX_QUOTE_LENGTH:
            raise ValueError(f"La cita de {item.get('author', 'autor desconocido')} no tiene una traducción válida")
        if not item.get("sourceUrl", "").startswith("https://"):
            raise ValueError(f"La cita de {item['author']} no tiene una fuente HTTPS")
        selected.append({**item, "quoteType": "bodybuilder"})

    arnold = next(item for item in selected if item["author"] == "Arnold Schwarzenegger")
    arnold.update(
        {
            "portrait": ARNOLD_PORTRAIT,
            "photoSourceUrl": ARNOLD_PHOTO_SOURCE,
            "photoCredit": ARNOLD_PHOTO_CREDIT,
        }
    )
    return {"schemaVersion": 1, "language": "es", "count": len(selected), "quotes": selected}


def main() -> None:
    payload = compact_payload()
    target.write_text(
        "window.fitnessQuotesData = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    bodybuilders = {item["author"] for item in payload["quotes"] if item["quoteType"] == "bodybuilder"}
    print(
        f"QUOTES_JS_OK quotes={payload['count']} bodybuilders={len(bodybuilders)} "
        f"authors={len({item['author'] for item in payload['quotes']})} bytes={target.stat().st_size} output={target}"
    )


if __name__ == "__main__":
    main()
