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
BODYBUILDER_QUOTES += (
    {"quoteOriginal": "I have never chased the next big thing; I have always chased greatness.", "quoteEs": "Nunca perseguí la siguiente gran novedad; siempre perseguí la grandeza.", "author": "Arnold Schwarzenegger", "authorContext": "Enfoque y propósito · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/build-a-foundation-that-no-one-can-tear-down"},
    {"quoteOriginal": "I don't just get through lifting, I get from it.", "quoteEs": "No solo cumplo con levantar pesas: también obtengo algo de ello.", "author": "Arnold Schwarzenegger", "authorContext": "Disfrute del entrenamiento · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/got-resistance"},
    {"quoteOriginal": "I choose IRON.", "quoteEs": "Yo elijo el hierro.", "author": "Arnold Schwarzenegger", "authorContext": "Preferencia por las pesas · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/got-resistance"},
    {"quoteOriginal": "You don't have to enter the next Mr. Olympia.", "quoteEs": "No tienes que competir en el próximo Mr. Olympia.", "author": "Arnold Schwarzenegger", "authorContext": "Metas personales · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/index.php/fitness/post/the-spark"},
    {"quoteOriginal": "You don't have to have a six-pack in six months.", "quoteEs": "No necesitas tener abdominales marcados en seis meses.", "author": "Arnold Schwarzenegger", "authorContext": "Expectativas realistas · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/index.php/fitness/post/the-spark"},
    {"quoteOriginal": "Commit to one percent a day.", "quoteEs": "Comprométete con dedicarle un uno por ciento del día.", "author": "Arnold Schwarzenegger", "authorContext": "Constancia diaria · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/index.php/fitness/post/the-spark"},
    {"quoteOriginal": "I train everything twice a week.", "quoteEs": "Entreno cada grupo muscular dos veces por semana.", "author": "Ronnie Coleman", "authorContext": "Frecuencia de entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/training-tips-every-mr-olympia-winner-history/"},
    {"quoteOriginal": "I rarely change exercises.", "quoteEs": "Rara vez cambio los ejercicios.", "author": "Ronnie Coleman", "authorContext": "Selección de ejercicios · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/training-tips-every-mr-olympia-winner-history/"},
    {"quoteOriginal": "I use big weights.", "quoteEs": "Uso cargas pesadas.", "author": "Ronnie Coleman", "authorContext": "Entrenamiento de fuerza · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/training-tips-every-mr-olympia-winner-history/"},
    {"quoteOriginal": "Walking lunges work because they're hard.", "quoteEs": "Las zancadas caminando funcionan porque son exigentes.", "author": "Ronnie Coleman", "authorContext": "Ejercicios para piernas · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/training-tips-every-mr-olympia-winner-history/"},
    {"quoteOriginal": "Some of my best chest development came from heavy dumbbell presses.", "quoteEs": "Parte de mi mejor desarrollo de pecho vino de presses pesados con mancuernas.", "author": "Ronnie Coleman", "authorContext": "Desarrollo del pecho · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/10-training-tips-legendary-ronnie-coleman/"},
    {"quoteOriginal": "Without new stimulation, the body won't grow bigger or stronger.", "quoteEs": "Sin nuevos estímulos, el cuerpo no crecerá ni ganará fuerza.", "author": "Lee Haney", "authorContext": "Adaptación al entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/athletes-celebrities/mr-olympias-eternal-wisdom/"},
    {"quoteOriginal": "I rotated among three deltoid phases.", "quoteEs": "Alternaba entre tres fases para entrenar los deltoides.", "author": "Lee Haney", "authorContext": "Variación planificada · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/athletes-celebrities/mr-olympias-eternal-wisdom/"},
    {"quoteOriginal": "The long-term secret is to get to know your body.", "quoteEs": "El secreto a largo plazo es aprender a conocer tu cuerpo.", "author": "Lee Haney", "authorContext": "Autorregulación · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/how-get-big/"},
    {"quoteOriginal": "Bodybuilding is an individual journey.", "quoteEs": "El culturismo es un camino individual.", "author": "Lee Haney", "authorContext": "Proceso personal · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/how-get-big/"},
    {"quoteOriginal": "Build a blueprint custom-made for you.", "quoteEs": "Construye un plan hecho a tu medida.", "author": "Lee Haney", "authorContext": "Planificación individual · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/how-get-big/"},
    {"quoteOriginal": "I could put 100% into one main set.", "quoteEs": "Podía dar el cien por ciento en una serie principal.", "author": "Dorian Yates", "authorContext": "Intensidad y enfoque · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/one-set-strategy/"},
    {"quoteOriginal": "It's tough, physically and mentally, to put everything into one main set.", "quoteEs": "Cuesta física y mentalmente entregarlo todo en una serie principal.", "author": "Dorian Yates", "authorContext": "Esfuerzo y concentración · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/one-set-strategy/"},
    {"quoteOriginal": "I train mine once per week, like every body part.", "quoteEs": "Los entreno una vez por semana, igual que cada grupo muscular.", "author": "Dorian Yates", "authorContext": "Frecuencia de entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/retro-athlete-dorian-yates/"},
    {"quoteOriginal": "A straight-ahead stance works best for me.", "quoteEs": "La postura con los pies al frente me funciona mejor.", "author": "Dorian Yates", "authorContext": "Ejecución y recorrido · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/retro-athlete-dorian-yates/"},
    {"quoteOriginal": "Never use momentum. Don't bounce.", "quoteEs": "No uses impulso ni rebotes.", "author": "Dorian Yates", "authorContext": "Control del movimiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/retro-athlete-dorian-yates/"},
    {"quoteOriginal": "I don't train and diet the same way I did ten years ago.", "quoteEs": "No entreno ni me alimento igual que hace diez años.", "author": "Frank Zane", "authorContext": "Adaptación de hábitos · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/uncategorized/know-more-grow-more/"},
    {"quoteOriginal": "Today I hope to learn something new.", "quoteEs": "Hoy espero aprender algo nuevo.", "author": "Frank Zane", "authorContext": "Aprendizaje continuo · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/uncategorized/know-more-grow-more/"},
    {"quoteOriginal": "Tomorrow I'll apply it to my workout.", "quoteEs": "Mañana lo aplicaré a mi entrenamiento.", "author": "Frank Zane", "authorContext": "Aplicación práctica · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/uncategorized/know-more-grow-more/"},
    {"quoteOriginal": "You have to have a good picture of your body in your mind before you can change it.", "quoteEs": "Necesitas imaginar claramente tu cuerpo antes de poder cambiarlo.", "author": "Frank Zane", "authorContext": "Visualización y objetivos · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/athletes-celebrities/bodybuilding-legend-frank-zane/"},
    {"quoteOriginal": "I taught mathematics for a long time.", "quoteEs": "Durante mucho tiempo enseñé matemáticas.", "author": "Frank Zane", "authorContext": "Formación personal · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/athletes-celebrities/bodybuilding-legend-frank-zane/"},
    {"quoteOriginal": "You don't have to reinvent the wheel.", "quoteEs": "No tienes que reinventar la rueda.", "author": "Phil Heath", "authorContext": "Simplicidad en la programación · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-tips/training-tips-2011-mr-olympia-phil-heath/"},
    {"quoteOriginal": "You might actually be doing more harm than good.", "quoteEs": "Podrías estar causando más perjuicio que beneficio.", "author": "Phil Heath", "authorContext": "Recuperación entre sesiones · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-tips/training-tips-2011-mr-olympia-phil-heath/"},
    {"quoteOriginal": "A stronger muscle is always a bigger one.", "quoteEs": "Un músculo más fuerte siempre es más grande.", "author": "Phil Heath", "authorContext": "Fuerza y desarrollo muscular · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-tips/training-tips-2011-mr-olympia-phil-heath/"},
    {"quoteOriginal": "I don't buy into that anymore.", "quoteEs": "Ya no estoy de acuerdo con eso.", "author": "Phil Heath", "authorContext": "Revisión de creencias · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-tips/training-tips-2011-mr-olympia-phil-heath/"},
    {"quoteOriginal": "The weight is just a tool.", "quoteEs": "El peso es solo una herramienta.", "author": "Kai Greene", "authorContext": "Enfoque en el músculo objetivo · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/legendary-backs-kai-greene/"},
    {"quoteOriginal": "Focus on the muscle, not on the weight.", "quoteEs": "Concéntrate en el músculo, no en el peso.", "author": "Kai Greene", "authorContext": "Conexión mente-músculo · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/legendary-backs-kai-greene/"},
    {"quoteOriginal": "If it ain't broken, don't fix it.", "quoteEs": "Si algo funciona, no lo cambies.", "author": "Kai Greene", "authorContext": "Consistencia y ajustes · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/kai-greenes-instagram-workout-videos/"},
    {"quoteOriginal": "The mindset you have determines the next step you take.", "quoteEs": "Tu mentalidad determina el siguiente paso que das.", "author": "Kai Greene", "authorContext": "Mentalidad y progreso · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/kai-greene-training-biceps-and-triceps/"},
    {"quoteOriginal": "When they say you can't, they show you their limits, not yours.", "quoteEs": "Cuando dicen que no puedes, muestran sus límites, no los tuyos.", "author": "Kai Greene", "authorContext": "Confianza y autonomía · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/kai-greene-trains-legs/"},
    {"quoteOriginal": "With shrugs, I don't hold contractions.", "quoteEs": "En los encogimientos no mantengo la contracción.", "author": "Jay Cutler", "authorContext": "Ejecución de encogimientos · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/retro-athlete-jay-cutler/"},
    {"quoteOriginal": "I just get full reps, up and down.", "quoteEs": "Hago repeticiones completas, de arriba abajo.", "author": "Jay Cutler", "authorContext": "Recorrido completo · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/retro-athlete-jay-cutler/"},
    {"quoteOriginal": "I'll sometimes do a little rest-pause for calves.", "quoteEs": "A veces uso pausas breves en las series de pantorrillas.", "author": "Jay Cutler", "authorContext": "Método de pausa breve · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/cutlers-calves/"},
    {"quoteOriginal": "Stick to the basics and work that full range of motion.", "quoteEs": "Mantén lo básico y trabaja todo el recorrido.", "author": "Jay Cutler", "authorContext": "Selección y recorrido de ejercicios · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/cutlers-calves/"},
    {"quoteOriginal": "I believe in straightforward training for the calves.", "quoteEs": "Creo en entrenar las pantorrillas de forma sencilla.", "author": "Jay Cutler", "authorContext": "Simplicidad del entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-routines/9-champion-bodybuilders-share-their-favorite-exercises/"},
)
# This article is hosted in Arnold Schwarzenegger's site but credited to Martin Rooney.
# Its first-person statements are excluded until their attribution is independently verified.
BODYBUILDER_QUOTES = tuple(
    quote for quote in BODYBUILDER_QUOTES
    if quote["sourceUrl"] != "https://www.schwarzenegger.com/fitness/post/got-resistance"
    and quote["quoteOriginal"] not in {
        "You don't have to have a six-pack in six months.",
        "Commit to one percent a day.",
        "I have never chased the next big thing; I have always chased greatness.",
    }
)
BODYBUILDER_QUOTES += (
    {"quoteOriginal": "Hard work works.", "quoteEs": "El trabajo duro da resultado.", "author": "Arnold Schwarzenegger", "authorContext": "Constancia y esfuerzo · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/build-a-foundation-that-no-one-can-tear-down"},
    {"quoteOriginal": "Consistency works.", "quoteEs": "La constancia da resultado.", "author": "Arnold Schwarzenegger", "authorContext": "Constancia diaria · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/build-a-foundation-that-no-one-can-tear-down"},
    {"quoteOriginal": "You need discipline.", "quoteEs": "Necesitas disciplina.", "author": "Arnold Schwarzenegger", "authorContext": "Disciplina personal · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/build-a-foundation-that-no-one-can-tear-down"},
    {"quoteOriginal": "You need to show up every day.", "quoteEs": "Tienes que presentarte cada día.", "author": "Arnold Schwarzenegger", "authorContext": "Constancia diaria · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/build-a-foundation-that-no-one-can-tear-down"},
    {"quoteOriginal": "Stop chasing the new. Start trusting the proven.", "quoteEs": "Deja de perseguir lo nuevo. Confía en lo que ya ha demostrado funcionar.", "author": "Arnold Schwarzenegger", "authorContext": "Fundamentos y consistencia · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/build-a-foundation-that-no-one-can-tear-down"},
    {"quoteOriginal": "Focus on the thing you're trying to hit.", "quoteEs": "Concéntrate en aquello que quieres trabajar.", "author": "Kai Greene", "authorContext": "Conexión mente-músculo · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/legendary-backs-kai-greene/"},
    {"quoteOriginal": "They respond better to a slightly higher rep range.", "quoteEs": "Responden mejor a un rango de repeticiones un poco más alto.", "author": "Jay Cutler", "authorContext": "Rango de repeticiones · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-routines/9-champion-bodybuilders-share-their-favorite-exercises/"},
)
BODYBUILDER_QUOTES += (
    {"quoteOriginal": "Growth never precedes recovery.", "quoteEs": "El crecimiento nunca precede a la recuperación.", "author": "Mike Mentzer", "authorContext": "Recuperación y crecimiento · traducción al español", "sourceUrl": "https://mikementzer.org/a-day-with-mike-mentzer/"},
    {"quoteOriginal": "You can train either hard or long.", "quoteEs": "Puedes entrenar con intensidad o durante mucho tiempo.", "author": "Mike Mentzer", "authorContext": "Intensidad y duración · traducción al español", "sourceUrl": "https://mikementzer.org/a-day-with-mike-mentzer/"},
    {"quoteOriginal": "The harder you train, the faster you grow.", "quoteEs": "Cuanto más intenso entrenas, más rápido creces.", "author": "Mike Mentzer", "authorContext": "Esfuerzo y adaptación · traducción al español", "sourceUrl": "https://mikementzer.org/a-day-with-mike-mentzer/"},
    {"quoteOriginal": "As the body changes, training requirements change.", "quoteEs": "Cuando el cuerpo cambia, también cambian las necesidades de entrenamiento.", "author": "Mike Mentzer", "authorContext": "Adaptación de la planificación · traducción al español", "sourceUrl": "https://mikementzer.org/as-the-body-changes-training-requirements-change-sticking-points-are-not-inevitable/"},
    {"quoteOriginal": "Sticking points are not inevitable.", "quoteEs": "Los estancamientos no son inevitables.", "author": "Mike Mentzer", "authorContext": "Progreso y ajustes · traducción al español", "sourceUrl": "https://mikementzer.org/as-the-body-changes-training-requirements-change-sticking-points-are-not-inevitable/"},
    {"quoteOriginal": "The stresses will continue to increase.", "quoteEs": "Las exigencias seguirán aumentando.", "author": "Mike Mentzer", "authorContext": "Carga y recuperación · traducción al español", "sourceUrl": "https://mikementzer.org/as-the-body-changes-training-requirements-change-sticking-points-are-not-inevitable/"},
    {"quoteOriginal": "An extra day or two of rest.", "quoteEs": "Un día o dos adicionales de descanso.", "author": "Mike Mentzer", "authorContext": "Descanso entre sesiones · traducción al español", "sourceUrl": "https://mikementzer.org/as-the-body-changes-training-requirements-change-sticking-points-are-not-inevitable/"},
    {"quoteOriginal": "Enjoy your training, enjoy your life.", "quoteEs": "Disfruta tu entrenamiento y disfruta tu vida.", "author": "Reg Park", "authorContext": "Entrenamiento y bienestar · traducción al español", "sourceUrl": "https://www.regpark.net/reg-park-a-hercules-for-our-time/"},
    {"quoteOriginal": "I would aim to be number one.", "quoteEs": "Mi objetivo sería llegar al primer lugar.", "author": "Reg Park", "authorContext": "Ambición y objetivos · traducción al español", "sourceUrl": "https://www.regpark.net/reg-park-a-hercules-for-our-time/"},
    {"quoteOriginal": "How you’ll function at seventy-five.", "quoteEs": "Cómo te sentirás y funcionarás a los setenta y cinco.", "author": "Reg Park", "authorContext": "Salud a largo plazo · traducción al español", "sourceUrl": "https://www.regpark.net/reg-park-a-hercules-for-our-time/"},
    {"quoteOriginal": "Training is like life; you get your ups and downs.", "quoteEs": "Entrenar se parece a la vida: hay altibajos.", "author": "Reg Park", "authorContext": "Constancia ante los altibajos · traducción al español", "sourceUrl": "https://archive.t-nation.com/training/the-reg-park-way-to-serious-size-and-strength/"},
)
BODYBUILDER_QUOTES += (
    {"quoteOriginal": "Training hard just feels right to me.", "quoteEs": "Entrenar con intensidad simplemente se siente bien.", "author": "Arnold Schwarzenegger", "authorContext": "Esfuerzo con propósito · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/intensity-vs-inanity"},
    {"quoteOriginal": "I always have an open mind.", "quoteEs": "Siempre mantengo la mente abierta.", "author": "Arnold Schwarzenegger", "authorContext": "Aprendizaje continuo · traducción al español", "sourceUrl": "https://schwarzenegger.com/fitness/post/the-other-side-of-strength"},
    {"quoteOriginal": "I'm asking you for only 1% now.", "quoteEs": "Por ahora, solo te pido dedicar el uno por ciento.", "author": "Arnold Schwarzenegger", "authorContext": "Pequeños pasos sostenibles · traducción al español", "sourceUrl": "https://www.schwarzenegger.com/fitness/post/just-1-percent"},
    {"quoteOriginal": "You don't have to feel like it.", "quoteEs": "No tienes que tener ganas para hacerlo.", "author": "Arnold Schwarzenegger", "authorContext": "Acción y hábitos · traducción al español", "sourceUrl": "https://schwarzenegger.com/fitness/post/you-dont-have-to-feel-like-it"},
    {"quoteOriginal": "I intend to lift one more pound, or get one more rep.", "quoteEs": "Me propongo levantar un poco más o completar una repetición más.", "author": "Ronnie Coleman", "authorContext": "Progresión gradual · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/bodybuilding-beginners/"},
    {"quoteOriginal": "As heavy as possible as many sets and reps as possible.", "quoteEs": "Tan pesado como sea posible y tantas series y repeticiones como sea posible.", "author": "Ronnie Coleman", "authorContext": "Esfuerzo en cada serie · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/how-be-hardcore/"},
    {"quoteOriginal": "I barely changed a thing for 20 years.", "quoteEs": "Apenas cambié nada durante veinte años.", "author": "Ronnie Coleman", "authorContext": "Constancia en el método · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/avoid-these-six-mistakes-gym/"},
    {"quoteOriginal": "Squats are the most technique-governed exercise ever invented.", "quoteEs": "La sentadilla es uno de los ejercicios más exigentes en técnica.", "author": "Ronnie Coleman", "authorContext": "Técnica y progreso · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/ask-mr-o-hip-squats/"},
    {"quoteOriginal": "The lifting is never done by that bodypart alone.", "quoteEs": "El levantamiento nunca depende de una sola parte del cuerpo.", "author": "Ronnie Coleman", "authorContext": "Coordinación muscular · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/ask-mr-o-building-best-abs-possible/"},
    {"quoteOriginal": "Can’t flex it, don’t wear it!", "quoteEs": "¡Si no puedes flexionarlo, no lo presumas!", "author": "Lee Haney", "authorContext": "Trabajo y desarrollo muscular · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/unhide-your-muscle/"},
    {"quoteOriginal": "I never needed a machine to train my chest.", "quoteEs": "Nunca necesité una máquina para entrenar el pecho.", "author": "Lee Haney", "authorContext": "Fundamentos del entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/haney-s-chest/"},
    {"quoteOriginal": "I always recommend pairing a push bodypart with a pull bodypart.", "quoteEs": "Siempre recomiendo combinar un grupo de empuje con uno de tracción.", "author": "Lee Haney", "authorContext": "Organización de la rutina · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/lee-haneys-opinion-training-splits/"},
    {"quoteOriginal": "The term for it is cycling.", "quoteEs": "A ese método se le llama periodización por ciclos.", "author": "Lee Haney", "authorContext": "Variación planificada · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/haneys-shoulder-cycle/"},
    {"quoteOriginal": "Objectivity is the rarest of virtues.", "quoteEs": "La objetividad es la virtud más escasa.", "author": "Lee Haney", "authorContext": "Evaluación honesta del progreso · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/lee-haney-how-keep-honest-perspective-your-bodybuilding-development/"},
    {"quoteOriginal": "No training method is wrong.", "quoteEs": "Ningún método de entrenamiento es incorrecto por sí mismo.", "author": "Dorian Yates", "authorContext": "Individualización del entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/value-volume-2/"},
    {"quoteOriginal": "I arrived at workouts of one all-out set per exercise.", "quoteEs": "Llegué a realizar una serie llevada al máximo por ejercicio.", "author": "Dorian Yates", "authorContext": "Intensidad y volumen · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/value-volume-2/"},
    {"quoteOriginal": "Develop a keen sense of your body’s limits.", "quoteEs": "Desarrolla una percepción clara de los límites de tu cuerpo.", "author": "Dorian Yates", "authorContext": "Autorregulación y seguridad · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/smart-bombing/"},
    {"quoteOriginal": "Train alone or find a serious-minded partner.", "quoteEs": "Entrena solo o busca un compañero que se tome esto en serio.", "author": "Dorian Yates", "authorContext": "Concentración durante la sesión · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/friends-these/"},
    {"quoteOriginal": "I’m also championing the rights of machines to co-exist with free weights.", "quoteEs": "También defiendo que las máquinas convivan con las pesas libres.", "author": "Dorian Yates", "authorContext": "Selección de herramientas · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/argument-machines/"},
    {"quoteOriginal": "Keep rest short and train with a partner.", "quoteEs": "Mantén breves los descansos y entrena con un compañero.", "author": "Frank Zane", "authorContext": "Ritmo de entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/workouts/workout-tips/frank-zanes-top-tips-classic-v-taper/"},
    {"quoteOriginal": "We just have to be patient and be good observers.", "quoteEs": "Solo tenemos que ser pacientes y observar bien.", "author": "Frank Zane", "authorContext": "Paciencia y observación · traducción al español", "sourceUrl": "https://www.muscleandstrength.com/articles/interview-with-mr-olympia-frank-zane.html"},
    {"quoteOriginal": "The answer is to become motivated through success.", "quoteEs": "La respuesta es encontrar motivación en los propios logros.", "author": "Frank Zane", "authorContext": "Motivación sostenible · traducción al español", "sourceUrl": "https://frankzane.com/the-golden-age-of-gains/"},
    {"quoteOriginal": "Keep a training diary.", "quoteEs": "Lleva un diario de entrenamiento.", "author": "Frank Zane", "authorContext": "Registro y seguimiento · traducción al español", "sourceUrl": "https://www.ironmanmagazine.com/train-with-zane/"},
    {"quoteOriginal": "Focus on one thing at a time.", "quoteEs": "Concéntrate en una cosa a la vez.", "author": "Frank Zane", "authorContext": "Atención y concentración · traducción al español", "sourceUrl": "https://frankzane.com/blog-32-frank-zane-workouts/"},
    {"quoteOriginal": "You have to constantly monitor your form.", "quoteEs": "Tienes que revisar constantemente tu técnica.", "author": "Phil Heath", "authorContext": "Técnica y aprendizaje motor · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/phil-heath-proper-technique-and-back-training/"},
    {"quoteOriginal": "Back health is No. 1 for you to be able to do this.", "quoteEs": "La salud de la espalda es prioritaria para poder entrenar.", "author": "Phil Heath", "authorContext": "Salud y continuidad · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/how-phil-heath-trains-wide-lats-and-detailed-back/"},
    {"quoteOriginal": "Slowing things down, removing ego, and focusing on quality.", "quoteEs": "Bajar el ritmo, dejar el ego y enfocarse en la calidad.", "author": "Phil Heath", "authorContext": "Control y calidad de ejecución · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/phil-heaths-training-tips-to-accelerate-muscle-growth/"},
    {"quoteOriginal": "It’s not all about getting up the most weight.", "quoteEs": "No todo consiste en levantar el mayor peso posible.", "author": "Phil Heath", "authorContext": "Esfuerzo ajustado al objetivo · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/pre-exhaust-yourself-size/"},
    {"quoteOriginal": "You should always aim to reduce everything to its lowest common denominator.", "quoteEs": "Conviene reducir las cosas a su principio más sencillo.", "author": "Kai Greene", "authorContext": "Simplicidad y enfoque · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/size-secret-3-dont-overthink-it/"},
    {"quoteOriginal": "Learn to connect your mind to the muscle.", "quoteEs": "Aprende a conectar la mente con el músculo.", "author": "Kai Greene", "authorContext": "Concentración durante el ejercicio · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/hulking-workout-kai-greene/"},
    {"quoteOriginal": "When they say you can’t, they show you their limits, not yours.", "quoteEs": "Cuando dicen que no puedes, muestran sus límites, no los tuyos.", "author": "Kai Greene", "authorContext": "Confianza y perseverancia · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/kai-greene-trains-legs/"},
    {"quoteOriginal": "It’s just whatever I feel comfortable with at the time.", "quoteEs": "Elijo lo que me resulta cómodo en ese momento.", "author": "Kai Greene", "authorContext": "Ajuste individual del entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/flex-news/weider-athlete-kais-corner/"},
    {"quoteOriginal": "With shrugs, I don’t hold contractions.", "quoteEs": "En los encogimientos, no mantengo la contracción.", "author": "Jay Cutler", "authorContext": "Control de la repetición · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/retro-athlete-jay-cutler/"},
    {"quoteOriginal": "I always made sure to hit them from different angles.", "quoteEs": "Siempre procuraba trabajarlas desde distintos ángulos.", "author": "Jay Cutler", "authorContext": "Variación de ejercicios · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/jay-cutlers-dynamic-leg-routine/"},
    {"quoteOriginal": "Visualize your muscle tightening and firing.", "quoteEs": "Visualiza cómo el músculo se contrae y se activa.", "author": "Jay Cutler", "authorContext": "Conexión mente-músculo · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/cutler-work-muscles-not-weight/"},
    {"quoteOriginal": "I’ve always been a volume trainer.", "quoteEs": "Siempre he entrenado con un volumen alto.", "author": "Jay Cutler", "authorContext": "Preferencias de entrenamiento · traducción al español", "sourceUrl": "https://www.muscleandfitness.com/flexonline/training/25-tips-greatness/"},
    {"quoteOriginal": "Some people just cannot tolerate exercise more than once every several, maybe even 10, days!", "quoteEs": "Algunas personas no toleran entrenar más de una vez cada varios días, quizá cada diez.", "author": "Mike Mentzer", "authorContext": "Recuperación individual · traducción al español", "sourceUrl": "https://mikementzer.org/how-often-should-you-train/"},
    {"quoteOriginal": "You’ve got to keep an accurate progress chart.", "quoteEs": "Tienes que llevar un registro preciso de tu progreso.", "author": "Mike Mentzer", "authorContext": "Registro y seguimiento · traducción al español", "sourceUrl": "https://mikementzer.org/how-often-should-you-train/"},
    {"quoteOriginal": "I always trained for power and size.", "quoteEs": "Siempre entrené para desarrollar fuerza y tamaño muscular.", "author": "Reg Park", "authorContext": "Fuerza y desarrollo · traducción al español", "sourceUrl": "https://www.regpark.eu/regbio.html"},
    {"quoteOriginal": "I tried increasing the poundage whenever possible.", "quoteEs": "Intentaba aumentar la carga siempre que podía.", "author": "Reg Park", "authorContext": "Progresión de cargas · traducción al español", "sourceUrl": "https://www.regpark.net/reg-park-a-hercules-for-our-time/"},
    {"quoteOriginal": "I found I enjoyed this system and it paid off.", "quoteEs": "Descubrí que disfrutaba este sistema y que daba resultado.", "author": "Reg Park", "authorContext": "Adherencia y progreso · traducción al español", "sourceUrl": "https://www.regpark.net/reg-park-a-hercules-for-our-time/"},
    {"quoteOriginal": "My training started in earnest about September 1948.", "quoteEs": "Mi entrenamiento en serio comenzó alrededor de septiembre de 1948.", "author": "Reg Park", "authorContext": "Inicio de una trayectoria · traducción al español", "sourceUrl": "https://www.regpark.eu/regbio.html"},
    {"quoteOriginal": "Keep an accurate progress chart so that you can monitor your progress.", "quoteEs": "Lleva un registro preciso para poder seguir tu progreso.", "author": "Mike Mentzer", "authorContext": "Registro y autorregulación · traducción al español", "sourceUrl": "https://mikementzer.org/how-often-should-you-train/"},
    {"quoteOriginal": "The goal is to perform the least amount of work required to stimulate optimal growth.", "quoteEs": "El objetivo es hacer el trabajo mínimo necesario para estimular el crecimiento óptimo.", "author": "Mike Mentzer", "authorContext": "Volumen mínimo eficaz · traducción al español", "sourceUrl": "https://mikementzer.org/mike-mentzer-fastest-route-ultimate-physique/"},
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
    "Mike Mentzer": (
        "retratos/mike-mentzer.jpg",
        "https://commons.wikimedia.org/wiki/File:Mike_Mentzer.jpg",
        "Qalamarchuk · CC0 1.0",
    ),
    "Reg Park": (
        "retratos/reg-park-oasis.webp",
        "https://commons.wikimedia.org/wiki/File:Reg_Park_Oasis.webp",
        "Crazybrain89 · CC BY-SA 4.0",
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
