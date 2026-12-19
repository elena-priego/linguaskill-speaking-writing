# -*- coding: utf-8 -*-
import json
from datetime import datetime
from .config import HISTORIAL, RESULTADOS, RAIZ


def cargar():
    if HISTORIAL.exists():
        try:
            return json.loads(HISTORIAL.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def guardar(lista):
    HISTORIAL.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")


def anadir(entrada):
    h = cargar(); h.append(entrada); guardar(h)


def ruta_carpeta(e):
    return RESULTADOS / e["carpeta"]          # siempre relativo: proyecto portable


def cargar_resultado(e):
    f = ruta_carpeta(e) / "resultado.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def area_de(e):
    return e.get("area", "speaking")          # entradas antiguas = speaking


def tests_hechos(area="speaking"):
    """{n: último intento de test completo}"""
    d = {}
    for e in cargar():
        if e["tipo"] == "test" and area_de(e) == area:
            d[e["test"]] = e
    return d


def intentos_parte(test, parte, area="speaking"):
    """Intentos (de test completo o práctica) en los que se hizo esa parte de ese test."""
    out = []
    for e in cargar():
        if area_de(e) == area and e["test"] == test and parte in e.get("resumen", {}):
            out.append(e)
    return out


def poner_nota(carpeta, nota):
    h = cargar()
    for e in h:
        if e["carpeta"] == carpeta:
            e["nota_ia"] = nota
    guardar(h)


def resumen_de(resultado):
    """Resumen por parte para el historial y las gráficas."""
    r = {}
    for parte, d in resultado["partes"].items():
        an = [x["analisis"] for x in d["respuestas"] if x.get("analisis")]
        if not an: continue
        pal = sum(a["palabras"] for a in an)
        hab = sum(a["duracion_hablada"] for a in an)
        r[parte] = {"palabras": pal, "wpm": round(pal / (hab / 60)) if hab > 3 else 0,
                    "pausas": sum(a["n_pausas"] for a in an),
                    "muletillas": sum(a["n_muletillas"] for a in an),
                    "uso_tiempo_pct": round(sum(a["uso_tiempo_pct"] or 0 for a in an) / len(an))}
    return r


def media_test(resumen):
    if not resumen: return {"wpm": 0, "pausas": 0, "muletillas": 0}
    v = list(resumen.values())
    return {"wpm": round(sum(x["wpm"] for x in v) / len(v)),
            "pausas": sum(x["pausas"] for x in v),
            "muletillas": sum(x["muletillas"] for x in v)}


def etiqueta_fecha(e):
    return datetime.fromisoformat(e["fecha"]).strftime("%d/%m/%Y %H:%M")


def actualizar(carpeta, **campos):
    h = cargar()
    for e in h:
        if e["carpeta"] == carpeta:
            e.update(campos)
    guardar(h)
