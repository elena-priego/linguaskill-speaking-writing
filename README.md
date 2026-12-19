# Linguaskill General – Speaking & Writing Simulator

Aplicación de escritorio para practicar las pruebas de **Speaking y Writing de Linguaskill General**.

Desarrollada en Python para Windows, permite realizar simulacros completos o practicar tareas individuales siguiendo la estructura y los tiempos del examen.

## Características

### Speaking
- Simulacros completos con las cuatro partes del examen.
- Práctica individual de cada parte.
- Grabación automática de las respuestas.
- Transcripción de audio en local mediante Whisper.
- Reproducción de las grabaciones y consulta de respuestas modelo.
- Análisis de fluidez: palabras por minuto, pausas, tiempo de respuesta y muletillas.
- Historial de resultados y evolución del rendimiento.
- Exportación de transcripciones y resultados en Markdown.

### Writing
- Práctica de las dos tareas: Email y Essay.
- Simulacros completos con un temporizador de 55 minutos.
- Editor con contador de palabras, párrafos y tiempo restante.
- Plantillas y respuestas modelo.
- Análisis automático de vocabulario, conectores y estructura del texto.
- Historial y exportación de resultados en Markdown.

### Otras funcionalidades
- Interfaz gráfica con Tkinter.
- Síntesis de voz local y mediante Edge TTS.
- Configuración de micrófono, modelo de transcripción y voz.
- Banco de ejercicios editable en formato JSON.
- Funcionamiento sin conexión a internet una vez instalados los modelos y generados los audios necesarios.
- Generación de una versión ejecutable para Windows (.exe).

## Tecnologías

- **Python 3.11+**
- **Tkinter:** interfaz gráfica.
- **SoundDevice:** grabación de audio.
- **Faster-Whisper:** transcripción de voz en local.
- **pyttsx3:** síntesis de voz local.
- **Edge TTS:** generación de voz neuronal.
- **PyInstaller:** generación del ejecutable para Windows.

## Instalación

### Requisitos
- Windows.
- Python 3.11 o superior.
- Micrófono para las prácticas de Speaking.

### Pasos

1. Clonar el repositorio:

   ```bash
   git clone <URL_DEL_REPOSITORIO>
   cd <CARPETA_DEL_PROYECTO>
   ```

2. Ejecutar `instalar.bat`.

   El instalador crea el entorno virtual e instala las dependencias. También permite descargar el modelo de Whisper (`small`).

3. Ejecutar `ejecutar.bat` para iniciar la aplicación.

La primera instalación requiere conexión a internet. Una vez descargados los modelos y generados los audios necesarios, las funciones locales pueden utilizarse sin conexión.

## Generación del ejecutable

Para generar una versión independiente de Python:

```text
herramientas\crear_exe.bat
```

El ejecutable se genera en:

```text
dist\LinguaskillSimulador\
```

Se puede distribuir y ejecutar copiando la carpeta completa a otro equipo Windows.

## Datos y almacenamiento

La aplicación utiliza archivos locales para almacenar los ejercicios, configuraciones y resultados.

| Directorio / archivo | Descripción |
|---|---|
| `datos/` | Bancos de ejercicios y plantillas. |
| `modelos/` | Modelos de transcripción. |
| `resultados/` | Grabaciones, transcripciones e historial. |
| `cache_tts/` | Audios generados mediante síntesis de voz. |
| `ajustes.json` | Configuración de la aplicación. |

Los resultados, modelos descargados, configuraciones personales y bancos importados no se incluyen en el repositorio.

## Estructura del proyecto

```text
main.py
instalar.bat
ejecutar.bat
requirements.txt
LICENSE

speaking/       Código de la aplicación
datos/          Ejercicios y plantillas
herramientas/   Scripts auxiliares e importadores
resultados/     Resultados locales
```

## Banco de ejercicios

El repositorio incluye material de práctica original en formato JSON:

- 25 ejercicios de Speaking.
- 15 tareas de Email.
- 15 tareas de Essay.

Los archivos se pueden modificar o ampliar para incorporar ejercicios propios.

También existen herramientas para importar material externo de Arno para uso personal. El contenido importado se almacena localmente y no forma parte del repositorio.

## Privacidad

Las grabaciones de voz se procesan localmente mediante Faster-Whisper. No se envían a servicios externos para su transcripción.

Edge TTS requiere conexión a internet y envía el texto del ejercicio para generar el audio, pero no utiliza las grabaciones del usuario.

## Aviso legal

Este es un proyecto personal e independiente, **no afiliado, respaldado ni patrocinado por Cambridge University Press & Assessment ni por Arno**.

Linguaskill es una marca registrada de Cambridge. Los ejercicios incluidos en este proyecto son originales y están creados con fines educativos y de práctica.

No se incluyen materiales oficiales protegidos por derechos de autor.

## Licencia

Este proyecto se distribuye bajo licencia [MIT](LICENSE).
