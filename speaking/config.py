# -*- coding: utf-8 -*-
"""Rutas y ajustes. TODO es relativo a la carpeta del proyecto (proyecto portable)."""
import json, os, sys
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
from pathlib import Path

# Con el .exe (PyInstaller) las carpetas de datos viven junto al ejecutable
RAIZ = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
LOCAL = DATOS / "local"             # banco importado de Arno (uso personal, fuera de git)
RESULTADOS = RAIZ / "resultados"
MODELOS = RAIZ / "modelos"          # modelo de Whisper (se descarga aquí)
CACHE_TTS = RAIZ / "cache_tts"      # audios de las voces ya generados
AJUSTES = RAIZ / "ajustes.json"
HISTORIAL = RESULTADOS / "historial.json"

SR = 16000
PAUSA_LARGA = 1.5   # segundos

DEFECTO = {
    "modelo_whisper": "small",      # small | medium
    "tts": "auto",                  # auto (edge-tts si hay internet, si no local) | local | edge
    "voz_edge": "en-GB-SoniaNeural",
    "velocidad_tts": 112,           # palabras/min aprox. para la voz local
    "dispositivo_entrada": None,    # None = micrófono por defecto de Windows
    "escala_tiempos": 1.0,          # 1.0 = tiempos reales del examen (usa 0.1 solo para pruebas)
    "fecha_examen": "",             # opcional, AAAA-MM-DD: se muestra la cuenta atrás en el inicio
}

def ajustes():
    a = dict(DEFECTO)
    if AJUSTES.exists():
        try:
            a.update(json.loads(AJUSTES.read_text(encoding="utf-8")))
        except Exception:
            pass
    if os.environ.get("SPEAKING_ESCALA"):
        a["escala_tiempos"] = float(os.environ["SPEAKING_ESCALA"])
    return a

def guardar_ajustes(a):
    AJUSTES.write_text(json.dumps(a, indent=1, ensure_ascii=False), encoding="utf-8")

for d in (RESULTADOS, MODELOS, CACHE_TTS):
    d.mkdir(parents=True, exist_ok=True)
