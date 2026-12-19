# Linguaskill General · Speaking + Writing — simulador de práctica

> **Aviso:** proyecto personal, **no afiliado a Cambridge University Press & Assessment ni a Arno**. «Linguaskill» es marca de Cambridge.
> Todos los ejercicios incluidos son **originales** (escritos para este proyecto con el formato del examen). Los PDFs y materiales oficiales
> tienen copyright y no se incluyen: consúltalos en [cambridgeenglish.org/exams-and-tests/linguaskill](https://www.cambridgeenglish.org/exams-and-tests/linguaskill/)
> (secciones de *preparation / sample tests*). Licencia del código: MIT.

Programa para Windows con dos módulos: **Speaking** (graba, transcribe en local y genera el informe) y **Writing** (editor con contador de palabras y
temporizador, análisis local y prompts de corrección).

Speaking sigue los tiempos y pitidos del examen real de Linguaskill General, graba tus respuestas, las transcribe **en local** (faster-whisper)
y genera un `.md` listo para que otra IA te corrija. Writing hace lo mismo con tus textos escritos.

- Interfaz: **tkinter** (viene con Python, cero dependencias gráficas y sin problemas de instalación en Windows).
- Grabación: `sounddevice` (WAV 16 kHz mono). Transcripción: `faster-whisper` (modelo `small`, inglés, timestamps por palabra).
- Voz de los audios: `pyttsx3` (local) y `edge-tts` (voz neuronal si hay internet; solo se envía el texto del ejercicio, nunca tu voz).

## Proyecto autocontenido y portátil
**Todo vive dentro de esta carpeta**, con rutas relativas:

| Carpeta / archivo | Qué contiene |
|---|---|
| `datos/ejercicios.json` | Banco propio de Speaking: 25 ejercicios × 5 partes (+ respuesta modelo) |
| `datos/escritura.json` | Banco propio de Writing: 15 emails + 15 essays (+ texto modelo) |
| `datos/local/` | (opcional, **no se sube a git**) banco importado de Arno; si existe, tiene prioridad |
| `datos/plantillas.json` | (opcional) tus plantillas; si no existe se usan las de `speaking/plantillas.py` |
| `modelos/` | Modelo de Whisper descargado (se usa sin internet) |
| `cache_tts/` | Audios de las voces ya generados |
| `resultados/` | Una carpeta por intento (WAV, `resultado.json`, `.md`; en Writing `email.txt`, `essay.txt`…) y `historial.json` |
| `ajustes.json` | Tus ajustes: modelo, voz, micrófono, fecha de examen opcional (se crea al guardarlos) |
| `.venv/` | Entorno virtual de Python |

**Desde GitHub:** `git clone <repo>`, doble clic en `instalar.bat` y luego `ejecutar.bat`. `modelos/`, `resultados/`, `ajustes.json` y `datos/local/` no se versionan.

**Para llevarla a otro ordenador:** copia la carpeta entera (con `modelos/`, `resultados/`…), borra `.venv` y haz doble clic en
`instalar.bat` en el PC nuevo (necesita internet solo esa vez; el modelo ya copiado no se vuelve a descargar). El entorno virtual
**no** es portable entre equipos; todo lo demás sí. Para un PC sin internet, haz el `pip download -r requirements.txt -d wheels`
en uno con internet y instala con `pip install --no-index --find-links wheels -r requirements.txt`.

## Instalación (paso a paso)
1. Instala Python 3.11 o superior desde python.org (marca **Add python.exe to PATH**).
2. Doble clic en **`instalar.bat`**. Crea `.venv`, instala dependencias y ofrece descargar el modelo `small` (~500 MB, una vez).
   Si lo saltas, se descargará solo en la primera transcripción (con internet) dentro de `modelos/`.
3. Doble clic en **`ejecutar.bat`** para abrir el programa.

Después de la instalación todo funciona **sin internet** si la voz está en `local`, o si los audios ya están en `cache_tts/`.
Tu voz nunca sale del ordenador.

## Ejecutable (.exe)
`herramientas\crear_exe.bat` genera `dist\LinguaskillSimulador\LinguaskillSimulador.exe` (PyInstaller, no necesita Python instalado).
El script copia `datos\` (y `modelos\` si existe) junto al `.exe`; si no, cópialas tú. `resultados\`, `cache_tts\` y `ajustes.json` se crean ahí
(son independientes de los de la carpeta del proyecto: copia `resultados\` si quieres conservar tu historial).
Para usar el banco de Arno con el `.exe`, ejecuta los importadores desde el proyecto y copia `datos\local\` junto al `.exe`.
Si cambias el código, vuelve a ejecutar `crear_exe.bat`.
Mueve la carpeta `LinguaskillSimulador` entera donde quieras y crea un acceso directo al `.exe`. No se sube a git (`dist/` está ignorado).

## Cómo se usa
**Pantalla inicial:** selector **Speaking | Writing**; lista de tests con scroll (25 en Speaking, 15 en Writing); los hechos (salen en verde con fecha, wpm, pausas y la nota de la IA si la anotaste),
acceso a práctica de partes o tareas sueltas, tarea libre de Writing, historial y ajustes (modelo Whisper, voz, micrófono, fecha de examen opcional).

**Modo examen (Test N completo, ~12 min):** warm-up de 4 preguntas (10 s cada una, no puntúa; sirve de prueba de micrófono:
la barrita de nivel abajo a la derecha debe moverse) → Parte 1 → 2.1 → 2.2 → 3 → 4. Barra **naranja** = preparación/lectura,
barra **verde** = hablar, **pitido** al empezar y al acabar; la grabación empieza y se corta sola. Sin pausa, sin plantillas, sin modelos.
Solo hay «Abandonar test» (con confirmación). Al terminar se transcribe todo y se crea `correccion_TestNN.md`.

| Parte | Secuencia |
|---|---|
| 1 Presentation | 40 s preparación (notas) → pitido → 60 s |
| 2.1 Summary | audio de la tutoría (notas) → pitido → 40 s |
| 2.2 Discussion | 20 s leer tema → 3 × (pregunta por voz → pitido → 20 s) |
| 3 Recommendation | 20 s mensaje → 60 s tarjeta con scroll → pitido → 90 s (mensaje y tarjeta visibles) |
| 4 Argument | 40 s preparación (notas) → pitido → 90 s |

**Modo práctica (parte suelta):** elige nº de ejercicio y parte. Antes de empezar ves tu **recordatorio de plantilla**
(apertura, conectores, cierre). Tienes ⏸ Pausa, ⏭ Terminar este tramo y ↺ Repetir la parte. Al acabar: transcripción,
▶ escuchar tu grabación, **respuesta modelo** (y texto del audio) con un botón, y **comparación automática con tu intento anterior**
de esa misma parte (modo repetición).

**Resultados / exportación:** botones «Copiar para la IA» y «Guardar como .md» (prompt de corrección literal + enunciado,
tiempo, métricas y transcripción con marcas `[pausa 2,3 s]` por parte). En **Historial** hay gráfica de wpm y pausas por test y
«Exportar TODOS los tests en un .md» para pedir análisis de errores recurrentes. Anota ahí la nota que te dé la IA.

## Módulo Writing (Linguaskill General, formato desde octubre de 2025)
Dos tareas: **Email** (≥50 palabras, 25 % de la nota) y **Essay de opinión** (≥250 palabras, 75 %), **55 minutos** en total (sugerencia: 15 + 40).

| Modo | Qué hace |
|---|---|
| **Examen** (Test N) | Email y essay en una sola sesión con **un único contador de 55 min**, pestañas Email/Essay, aviso a los 15 min, entrega automática a los 55. Sin pausa, plantillas ni modelo. Autoguardado cada 30 s en `resultados/<fecha>_WritingNN/`. |
| **Práctica** | Una tarea suelta con cuenta atrás opcional (15 / 40 min), ⏸ pausa, **plantilla** visible (se oculta con la casilla «Plantilla»; editable en `datos/plantillas.json`, claves `email` y `essay`) y, al terminar, texto modelo y comparación con tu intento anterior. |
| **Libre** | Pegas tu propio enunciado (p. ej. de un libro impreso), eliges email/essay y minutos. Sin modelo. |

Mientras escribes ves **palabras** (rojo hasta el mínimo, verde después), **párrafos** (objetivo 4–5 en el essay), frases y tiempo.
Al terminar, un análisis **local** (sin IA) mide palabras, párrafos, longitud media de frase, conectores usados/repetidos y palabras comodín
(*also, good, important, people…*). Esas cifras van en la exportación porque las IAs cuentan mal las palabras.

**Exportación** (botones «Copiar para la IA» / «Guardar como .md»): prompt de corrección + enunciado + tu texto + «Datos medidos por la app».
Hay prompt de **Essay** (los 3 criterios de la rúbrica de Cambridge, 7 secciones), de **Email**, de **test completo** (ponderación 25/75 y nota global)
y, desde Historial, «Exportar TODOS» para detectar errores recurrentes. Los prompts piden nota en escala Cambridge (140–199), citar tu frase literal,
no reescribir el texto entero, avisar cuando no estén seguros y cerrar con «3 cosas concretas a practicar».

## Métricas
Por respuesta: tiempo realmente hablado frente al disponible, palabras, palabras por minuto (sobre el tiempo hablado), tiempo que tardas
en empezar, pausas >1,5 s (con su posición; se detectan por energía de audio y por huecos entre palabras) y muletillas
(um, uh, er, you know, like). Limitación: Whisper tiende a «limpiar» los um/uh; se le sugiere conservarlos pero algunos se perderán.
«like» solo cuenta como muletilla si va aislado por comas o pausas.

## Banco de ejercicios
- Banco **propio y original** versionado en el repo: Speaking 25 × 5 partes (`datos/ejercicios.json`) y Writing 15 + 15 (`datos/escritura.json`).
  Son JSON editables: puedes añadir los tuyos con el mismo formato.
- **Importar de Arno (solo uso personal, necesita internet):** `.venv\Scripts\python herramientas\importar_arno.py` (Speaking) y
  `importar_arno_escritura.py` (Writing). Escriben en `datos/local/`, **ignorada por git**, y no tocan el banco propio. Los 15 ejercicios de Arno ocupan
  los tests 1–15 y los demás siguen siendo del banco propio. Para volver al banco propio, borra `datos/local/`. No subas ese contenido a ningún repositorio.
  En Arno no hay puntos clave del 2.1 ni posturas separadas en la Parte 4.
- Voces: los audios de 2.1 duran ≈ 55–70 s (más cortos que los ~90 s del examen real).

## Estructura del repositorio
```
main.py  ejecutar.bat  instalar.bat  requirements.txt  LICENSE
speaking/   código (app, runner, audio, análisis, escritura_*.py, historial…)
datos/      banco propio (ejercicios.json, escritura.json) · plantillas.json opcional · local/ (ignorado)
herramientas/  importadores de Arno, descarga del modelo, crear_exe.bat
resultados/ tus intentos (ignorado salvo .gitkeep)
```
