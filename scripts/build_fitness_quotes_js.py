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
    "La constancia convierte un buen plan en resultados que puedes medir.",
    "Controlar el recorrido también es progresar.",
    "Una repetición limpia construye más que un impulso.",
    "Descansar lo suficiente te prepara para la siguiente serie.",
    "Registra lo que haces; los datos ayudan a avanzar.",
    "Ajusta la carga para terminar fuerte y mantener la técnica.",
    "Tu ritmo importa más que competir con quien entrena a tu lado.",
    "Si la técnica se rompe, baja el peso y recupera el control.",
    "Entrena con paciencia: los cambios sólidos toman tiempo.",
    "Haz una pausa, recupera el aliento y vuelve con intención.",
    "Mantén el esfuerzo dentro de un rango que puedas repetir.",
    "La movilidad también abre espacio para moverte mejor.",
    "Un buen calentamiento prepara el cuerpo para el trabajo principal.",
    "Cada lado merece el mismo control, no la misma prisa.",
    "Celebra el avance y guarda energía para la próxima sesión.",
    "El objetivo es entrenar bien hoy y poder volver mañana.",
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
        "quoteOriginal": "Give me 15 minutes a day.",
        "quoteEs": "Dame 15 minutos al día.",
        "author": "Arnold Schwarzenegger",
        "authorContext": "Constancia y salud · traducción al español",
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
        "quoteOriginal": "I try to lift as heavy as I can but always get at least 10 reps.",
        "quoteEs": "Procuro levantar lo más pesado posible y completar al menos 10 repeticiones.",
        "author": "Ronnie Coleman",
        "authorContext": "Esfuerzo y repeticiones · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/ronnie-talks-biceps/",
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
        "quoteOriginal": "My goal is to get a good pump—that's it.",
        "quoteEs": "Mi objetivo es lograr una buena congestión; eso es todo.",
        "author": "Frank Zane",
        "authorContext": "Objetivo y enfoque de la sesión · traducción al español",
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
        "quoteOriginal": "You have to first learn how to do exercises correctly.",
        "quoteEs": "Primero tienes que aprender a ejecutar bien los ejercicios.",
        "author": "Phil Heath",
        "authorContext": "Técnica de ejecución · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/phil-heath-proper-technique-and-back-training/",
    },
    {
        "quoteOriginal": "Motivation is something that is within.",
        "quoteEs": "La motivación nace de algo que llevas dentro.",
        "author": "Kai Greene",
        "authorContext": "Motivación y propósito · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/kai-greene-training-abs-and-finding-motivation/",
    },
    {
        "quoteOriginal": "I just worry about getting into the muscle as effectively as possible—even if you think it's light.",
        "quoteEs": "Me concentro en trabajar el músculo con eficacia, aunque la carga parezca ligera.",
        "author": "Kai Greene",
        "authorContext": "Conexión muscular y carga · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/training-day-kai-greene/",
    },
    {
        "quoteOriginal": "I say be patient and be consistent.",
        "quoteEs": "Mi consejo es tener paciencia y ser constante.",
        "author": "Jay Cutler",
        "authorContext": "Paciencia y constancia · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/evolution-jay-cutlers-training/",
    },
)
BODYBUILDER_PORTRAITS = {
    "Arnold Schwarzenegger": (
        "retratos/arnold-schwarzenegger-eu-2026.jpg",
        "https://commons.wikimedia.org/wiki/File:Arnold_Schwarzenegger_in_2026.jpg",
        "Alex Halada / Unión Europea, 2026 · CC BY 4.0",
    ),
    "Ronnie Coleman": (
        "retratos/ronnie-coleman-fibo-2014.jpg",
        "https://commons.wikimedia.org/wiki/File:Ronnie_Coleman_FIBO2014.jpg",
        "Health Gauge · CC BY 2.0",
    ),
    "Lee Haney": (
        "retratos/lee-haney-fitness-gov.jpg",
        "https://commons.wikimedia.org/wiki/File:Lee_Haney.jpg",
        "President's Council on Physical Fitness and Sports · dominio público de EE. UU.",
    ),
    "Dorian Yates": (
        "retratos/dorian-yates-2016.png",
        "https://commons.wikimedia.org/wiki/File:Dorian_yates.png",
        "Beaverino · CC BY-SA 4.0",
    ),
    "Frank Zane": (
        "retratos/frank-zane-2011.jpg",
        "https://commons.wikimedia.org/wiki/File:Frank_Zane_2011_Shankbone.JPG",
        "David Shankbone · CC BY 3.0",
    ),
    "Phil Heath": (
        "retratos/phil-heath-2015.jpg",
        "https://commons.wikimedia.org/wiki/File:Philheath_(cropped).jpg",
        "Vectornekki · CC BY-SA 4.0",
    ),
    "Kai Greene": (
        "retratos/kai-greene-2009.jpg",
        "https://www.localfitness.com.au/",
        "Photo by: www.localfitness.com.au",
    ),
    "Jay Cutler": (
        "retratos/jay-cutler-usmc-2014.jpg",
        "https://commons.wikimedia.org/wiki/File:Jay_Cutler_Aug_2014.JPG",
        "Cpl. Kate Seiler / U.S. Marine Corps · dominio público de EE. UU.",
    ),
}


def compact_payload() -> dict:
    """Build a small Spanish catalog of original and sourced bodybuilder quotes."""
    if len(BODYBUILDER_QUOTES) < 12 or len({item["author"] for item in BODYBUILDER_QUOTES}) < 8:
        raise ValueError("La selección debe cubrir al menos doce citas de ocho culturistas distintos")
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
        if item["author"] not in BODYBUILDER_PORTRAITS:
            raise ValueError(f"Falta un retrato con atribución para {item['author']}")
        portrait, photo_source, photo_credit = BODYBUILDER_PORTRAITS[item["author"]]
        if not (target.parent / portrait).is_file():
            raise ValueError(f"No existe el retrato local de {item['author']}: {portrait}")
        selected.append(
            {
                **item,
                "portrait": portrait,
                "photoSourceUrl": photo_source,
                "photoCredit": photo_credit,
                "quoteType": "bodybuilder",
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
