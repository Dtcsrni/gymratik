"""Genera el módulo local de frases que consume la rutina autocontenida."""

from pathlib import Path
import json


root = Path(__file__).resolve().parents[1]
target = root / "data" / "rutinas_autocontenidas" / "frases_fitness" / "fitness_quotes.js"
MAX_QUOTE_LENGTH = 220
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
        "quoteOriginal": "I don’t count the reps, I make the reps count.",
        "quoteEs": "No cuento las repeticiones: hago que cada una cuente.",
        "author": "Arnold Schwarzenegger",
        "authorContext": "Intención en cada repetición · traducción al español",
        "sourceUrl": "https://www.schwarzenegger.com/fitness/post/got-resistance",
    },
    {
        "quoteOriginal": "I love to lift, plain and simple.",
        "quoteEs": "Me encanta levantar pesas, así de simple.",
        "author": "Arnold Schwarzenegger",
        "authorContext": "Disfrute del entrenamiento · traducción al español",
        "sourceUrl": "https://www.schwarzenegger.com/fitness/post/got-resistance",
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
        "quoteOriginal": "I would have trained harder!",
        "quoteEs": "¡Habría entrenado todavía más duro!",
        "author": "Ronnie Coleman",
        "authorContext": "Dedicación al entrenamiento · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/10-training-tips-legendary-ronnie-coleman/",
    },
    {
        "quoteOriginal": "You can’t rush it. Building a great physique takes time—years, not months.",
        "quoteEs": "No puedes apresurarlo. Construir un gran físico lleva años, no meses.",
        "author": "Lee Haney",
        "authorContext": "Progreso y paciencia · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/you-cant-rush-great-physique/",
    },
    {
        "quoteOriginal": "With the proper motivation, you can do anything.",
        "quoteEs": "Con la motivación adecuada, puedes lograr cualquier cosa.",
        "author": "Lee Haney",
        "authorContext": "Motivación y disciplina · traducción al español",
        "sourceUrl": "https://www.latimes.com/archives/la-xpm-1988-07-07-sp-8234-story.html",
    },
    {
        "quoteOriginal": "I knew I would be great.",
        "quoteEs": "Sabía que llegaría a ser grande.",
        "author": "Lee Haney",
        "authorContext": "Confianza y visión · traducción al español",
        "sourceUrl": "https://www.latimes.com/archives/la-xpm-1988-07-07-sp-8234-story.html",
    },
    {
        "quoteOriginal": "I combined that information with my own training experience and listened to my body.",
        "quoteEs": "Combiné esa información con mi experiencia de entrenamiento y escuché a mi cuerpo.",
        "author": "Dorian Yates",
        "authorContext": "Experiencia y autorregulación · traducción al español",
        "sourceUrl": "https://www.fitness.ee/en/dorian-yates-interview/",
    },
    {
        "quoteOriginal": "I never trained for more than an hour.",
        "quoteEs": "Nunca entrenaba durante más de una hora.",
        "author": "Dorian Yates",
        "authorContext": "Duración de las sesiones · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/athletes-celebrities/interviews/dorian-yates-talks-old-school-training-on-the-menace-podcast/",
    },
    {
        "quoteOriginal": "It’s the little details about how you lift the weight, and how you control the weight.",
        "quoteEs": "Los pequeños detalles importan: cómo levantas y controlas el peso.",
        "author": "Dorian Yates",
        "authorContext": "Control de la carga · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/athletes-celebrities/interviews/dorian-yates-talks-old-school-training-on-the-menace-podcast/",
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
        "quoteOriginal": "I use the EARN equation—Exercise, Attitude, Relaxation, and Nutrition.",
        "quoteEs": "Uso la fórmula EARN: ejercicio, actitud, relajación y nutrición.",
        "author": "Frank Zane",
        "authorContext": "Equilibrio entre entrenamiento y hábitos · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/athletes-celebrities/bodybuilding-legend-frank-zane/",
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
        "quoteOriginal": "The goal is to find out what works.",
        "quoteEs": "El objetivo es descubrir qué te funciona.",
        "author": "Phil Heath",
        "authorContext": "Selección de ejercicios · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-tips/training-tips-2011-mr-olympia-phil-heath/",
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
        "quoteOriginal": "Over the past 20 years in bodybuilding, I’ve been working to create a masterpiece.",
        "quoteEs": "Durante 20 años en el culturismo, he trabajado para crear una obra maestra.",
        "author": "Kai Greene",
        "authorContext": "Visión y desarrollo · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/bis-kais/",
    },
    {
        "quoteOriginal": "I say be patient and be consistent.",
        "quoteEs": "Mi consejo es tener paciencia y ser constante.",
        "author": "Jay Cutler",
        "authorContext": "Paciencia y constancia · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/evolution-jay-cutlers-training/",
    },
    {
        "quoteOriginal": "Work traps from as many angles as possible.",
        "quoteEs": "Trabaja los trapecios desde tantos ángulos como sea posible.",
        "author": "Jay Cutler",
        "authorContext": "Variedad de ángulos · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/retro-athlete-jay-cutler/",
    },
    {
        "quoteOriginal": "There’s no right way.",
        "quoteEs": "No existe una única forma correcta.",
        "author": "Jay Cutler",
        "authorContext": "Ajustes personales de entrenamiento · traducción al español",
        "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/retro-athlete-jay-cutler/",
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
        "https://commons.wikimedia.org/wiki/File:Kai_Greene_IFBB_2009_Australia_3.jpg",
        "Photo by: www.localfitness.com.au",
    ),
    "Jay Cutler": (
        "retratos/jay-cutler-usmc-2014.jpg",
        "https://commons.wikimedia.org/wiki/File:Jay_Cutler_Aug_2014.JPG",
        "Cpl. Kate Seiler / U.S. Marine Corps · dominio público de EE. UU.",
    ),
}


def compact_payload() -> dict:
    """Build a compact Spanish catalog of sourced bodybuilder quotes."""
    if len(BODYBUILDER_QUOTES) < 24 or len({item["author"] for item in BODYBUILDER_QUOTES}) < 8:
        raise ValueError("La selección debe cubrir al menos veinticuatro citas de ocho culturistas distintos")
    selected = []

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
    if any(item["quoteType"] != "bodybuilder" for item in selected):
        raise ValueError("El catálogo solo puede contener citas atribuidas a culturistas")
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
