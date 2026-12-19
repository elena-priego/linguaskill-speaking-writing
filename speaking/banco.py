# -*- coding: utf-8 -*-
import json
from .config import DATOS, LOCAL

PARTES = ["p1", "p2_1", "p2_2", "p3", "p4"]
NOMBRES = {"p1": "Parte 1 · Presentation", "p2_1": "Parte 2.1 · Summary",
           "p2_2": "Parte 2.2 · Discussion", "p3": "Parte 3 · Recommendation",
           "p4": "Parte 4 · Argument"}
# segundos reales del examen
TIEMPOS = {"p1": dict(prep=40, habla=60), "p2_1": dict(habla=40), "p2_2": dict(lectura=20, habla=20),
           "p3": dict(msg=20, visual=60, habla=90), "p4": dict(prep=40, habla=90)}

_cache = {}


def _leer(nombre):
    """Prefiere datos/local/<nombre> (importado de Arno, ignorado por git) y si no, el banco propio."""
    if nombre not in _cache:
        f = LOCAL / nombre
        if not f.exists():
            f = DATOS / nombre
        _cache[nombre] = json.loads(f.read_text(encoding="utf-8"))
    return _cache[nombre]


def cargar():
    return _leer("ejercicios.json")


def ejercicio(parte, n):
    return cargar()["partes"][parte][n - 1]


def calentamiento():
    return cargar()["calentamiento"]


def n_tests():
    return len(cargar()["partes"]["p1"])


# ------------------------------------------------------------------ Writing
TAREAS_W = ["email", "essay"]
NOMBRES_W = {"email": "Tarea 1 · Email", "essay": "Tarea 2 · Essay"}
# minutos del examen real (Linguaskill General Writing desde oct/2025)
MIN_PALABRAS = {"email": 50, "essay": 250}
PESO = {"email": 25, "essay": 75}
MINUTOS_TOTAL = 55
MINUTOS_SUGERIDOS = {"email": 15, "essay": 40}


def cargar_escritura():
    return _leer("escritura.json")


def tarea_escritura(tipo, n):
    return cargar_escritura()[tipo][n - 1]


def n_tests_escritura():
    d = cargar_escritura()
    return min(len(d["email"]), len(d["essay"]))
