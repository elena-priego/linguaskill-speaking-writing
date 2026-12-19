# -*- coding: utf-8 -*-
"""Transcripción local (faster-whisper) y métricas de fluidez."""
import re
import numpy as np
from .config import MODELOS, SR, PAUSA_LARGA
from .audio import leer_wav

_modelo = {}

def cargar_modelo(nombre="small", progreso=None):
    """Carga (y descarga la primera vez, dentro de modelos/) el modelo de Whisper."""
    if nombre not in _modelo:
        from faster_whisper import WhisperModel
        if progreso: progreso("Cargando modelo Whisper '%s' (la primera vez se descarga, ~500 MB)…" % nombre)
        _modelo[nombre] = WhisperModel(nombre, device="cpu", compute_type="int8",
                                       download_root=str(MODELOS))
    return _modelo[nombre]


def modelo_descargado(nombre):
    return any(nombre in p.name for p in MODELOS.glob("models--*")) if MODELOS.exists() else False


# ---------------------------------------------------------------- pausas por energía
def silencios(x, sr=SR, minimo=PAUSA_LARGA):
    """Intervalos de silencio > minimo DENTRO del habla (entre primera y última palabra)."""
    if len(x) < sr:
        return [], 0.0, 0.0
    f = int(sr * 0.02)
    n = len(x) // f
    rms = np.sqrt(np.mean((x[: n * f].reshape(n, f).astype(np.float32) / 32768.0) ** 2, axis=1))
    suelo = np.percentile(rms, 10)
    umbral = max(0.006, suelo * 3.0, np.percentile(rms, 95) * 0.06)
    voz = rms > umbral
    # suavizar: huecos de <120 ms no cuentan como silencio
    idx = np.where(voz)[0]
    if len(idx) == 0:
        return [], 0.0, 0.0
    ini, fin = idx[0], idx[-1]
    sil, i = [], ini
    while i <= fin:
        if not voz[i]:
            j = i
            while j <= fin and not voz[j]:
                j += 1
            dur = (j - i) * 0.02
            if dur >= minimo:
                sil.append((i * 0.02, j * 0.02))
            i = j
        else:
            i += 1
    return sil, ini * 0.02, fin * 0.02


MULETILLAS = [("um", r"\b(?:um+|umm+|erm+)\b"), ("uh", r"\b(?:uh+|uhh+|ah+)\b"),
              ("er", r"\ber+\b"), ("you know", r"\byou know\b")]


def fmt(s):
    return ("%.1f" % s).replace(".", ",")


def contar_muletillas(palabras):
    """palabras: lista de str ya normalizadas. 'like' solo cuenta si va aislado por comas/pausas."""
    txt = " ".join(palabras)
    res = {}
    for nombre, pat in MULETILLAS:
        c = len(re.findall(pat, txt))
        if c: res[nombre] = c
    return res


def analizar(wav, tiempo_disponible, ajustes, progreso=None):
    x, sr = leer_wav(wav)
    dur_total = len(x) / sr
    res = {"archivo": str(wav.name), "tiempo_disponible": tiempo_disponible,
           "duracion_grabada": round(dur_total, 1)}
    sil, ini, fin = silencios(x, sr)
    m = cargar_modelo(ajustes["modelo_whisper"], progreso)
    segs, _ = m.transcribe(
        np.asarray(x, dtype=np.float32) / 32768.0, language="en", word_timestamps=True,
        beam_size=5, vad_filter=False, condition_on_previous_text=False,
        initial_prompt="Um, so, uh, I think, you know, er, like, well, erm...")
    palabras = []
    for s in segs:
        for w in (s.words or []):
            t = w.word.strip()
            if t:
                palabras.append({"t": t, "ini": round(w.start, 2), "fin": round(w.end, 2)})
    limpias = [re.sub(r"[^a-z']", "", p["t"].lower()) for p in palabras]
    # pausas: por energía (fiable) + huecos grandes entre palabras no cubiertos
    pausas = [(a, b) for a, b in sil]
    for i in range(1, len(palabras)):
        a, b = palabras[i - 1]["fin"], palabras[i]["ini"]
        if b - a >= PAUSA_LARGA and not any(pa < b and pb > a for pa, pb in pausas):
            pausas.append((a, b))
    pausas.sort()
    n_pal = len([w for w in limpias if w])
    if palabras:
        hablado = max(0.1, palabras[-1]["fin"] - palabras[0]["ini"])
        inicio_habla = palabras[0]["ini"]
    else:
        hablado, inicio_habla = 0.0, None
    # transcripción con marcas
    partes, usadas = [], set()
    for i, p in enumerate(palabras):
        for k, (a, b) in enumerate(pausas):
            if k not in usadas and b - 0.35 <= p["ini"] and a <= p["ini"]:
                if i > 0:
                    partes.append("[pausa %s s]" % fmt(b - a))
                usadas.add(k)
        partes.append(p["t"])
    for k, (a, b) in enumerate(pausas):
        if k not in usadas and palabras and a >= palabras[-1]["fin"] - 0.2:
            pass   # silencio final: no es pausa interna
    mu = contar_muletillas(limpias)
    # 'like' como muletilla: rodeado de comas o pausas
    txt = " ".join(partes)
    like_f = len(re.findall(r",\s*like[,\s]|\blike,|\[pausa [\d,]+ s\]\s*like\b", txt, flags=re.I))
    if like_f: mu["like"] = like_f
    like_total = limpias.count("like")
    res.update({
        "palabras": n_pal,
        "duracion_hablada": round(hablado, 1),
        "uso_tiempo_pct": round(100 * hablado / tiempo_disponible) if tiempo_disponible else None,
        "wpm": round(n_pal / (hablado / 60.0)) if hablado > 3 else 0,
        "wpm_sobre_tiempo": round(n_pal / (tiempo_disponible / 60.0)) if tiempo_disponible else 0,
        "tardo_en_empezar": inicio_habla,
        "pausas": [{"inicio": round(a, 1), "duracion": round(b - a, 1)} for a, b in pausas],
        "n_pausas": len(pausas),
        "muletillas": mu, "n_muletillas": sum(mu.values()), "like_total": like_total,
        "transcripcion": txt.strip(), "transcripcion_limpia": " ".join(p["t"] for p in palabras),
    })
    return res
