# -*- coding: utf-8 -*-
"""Análisis local (sin IA) de un texto escrito: palabras, párrafos, frases, conectores y repeticiones.
Las IAs cuentan mal las palabras, por eso estas cifras se incluyen en la exportación."""
import re
from collections import Counter

CONECTORES = {
    "añadir": ["also", "moreover", "furthermore", "in addition", "besides", "additionally", "as well as"],
    "contrastar": ["however", "but", "although", "though", "even though", "while", "whereas", "on the other hand",
                   "despite", "in spite of", "nevertheless", "nonetheless", "yet", "admittedly", "unlike"],
    "causa/efecto": ["because", "since", "as a result", "therefore", "consequently", "due to", "thus",
                     "for this reason", "that is why", "this is why", "so"],
    "ejemplo": ["for example", "for instance", "such as"],
    "orden": ["firstly", "first of all", "secondly", "thirdly", "finally", "lastly", "to begin with",
              "in the first place", "to start with"],
    "conclusión": ["in conclusion", "to sum up", "to conclude", "overall", "all in all", "in short",
                   "all things considered", "to summarise", "to summarize"],
    "opinión": ["in my opinion", "i believe", "i think", "i would argue", "from my point of view",
                "personally", "it seems to me", "i strongly believe", "i firmly believe"],
}

# palabras que conviene vigilar por abuso
VIGILADAS = ["also", "good", "bad", "important", "people", "very", "thing", "things", "many", "a lot",
             "really", "nice", "big", "get", "make", "think", "so", "but"]

VACIAS = set("""the a an and or but of to in on at for with from by as is are was were be been being it its this that
these those i you he she we they me my your his her our their them us not no do does did have has had will would can
could should may might must than then there here which who whom whose what when where why how if so very just also
about into over after before more most some any each other such only own same too up out one two""".split())

_PAL = re.compile(r"[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ'’]+(?:-[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ'’]+)*")


def palabras(texto):
    return _PAL.findall(texto or "")


def parrafos(texto):
    return [p for p in re.split(r"\n+", (texto or "").strip()) if p.strip()]


def frases(texto):
    return [s for s in re.split(r"(?<=[.!?])\s+", (texto or "").strip()) if s.strip()]


def _contar(texto_min, expr):
    return len(re.findall(r"(?<![\w'])" + re.escape(expr) + r"(?![\w'])", texto_min))


def analizar(texto, segundos=None, minimo=None):
    """Devuelve un dict con las métricas; `segundos` = tiempo usado en esa tarea."""
    pals = palabras(texto)
    pars = parrafos(texto)
    fr = frases(texto)
    low = (texto or "").lower()
    low_n = low.replace("’", "'")
    conect = {}
    for cat, lst in CONECTORES.items():
        usados = {c: _contar(low_n, c) for c in lst}
        usados = {c: n for c, n in usados.items() if n}
        if usados:
            conect[cat] = usados
    n_con = sum(sum(v.values()) for v in conect.values())
    repetidos = {c: n for v in conect.values() for c, n in v.items() if n >= 3}
    cuenta = Counter(w.lower().replace("’", "'") for w in pals)
    frecuentes = {w: n for w, n in cuenta.most_common()
                  if n >= 4 and len(w) >= 4 and w not in VACIAS}
    frecuentes = dict(list(frecuentes.items())[:8])
    vig = {w: _contar(low_n, w) for w in VIGILADAS}
    vig = {w: n for w, n in vig.items() if n >= 2 and w not in ("so", "but")} | \
          {w: n for w, n in vig.items() if n >= 4 and w in ("so", "but")}
    return {
        "palabras": len(pals),
        "minimo": minimo,
        "cumple_minimo": (len(pals) >= minimo) if minimo else None,
        "parrafos": len(pars),
        "frases": len(fr),
        "palabras_por_frase": round(len(pals) / len(fr), 1) if fr else 0,
        "conectores": conect,
        "n_conectores": n_con,
        "conectores_repetidos": repetidos,
        "palabras_repetidas": frecuentes,
        "palabras_vigiladas": vig,
        "segundos": round(segundos) if segundos is not None else None,
    }


def fmt_tiempo(seg):
    if seg is None: return "?"
    return "%d min %02d s" % (seg // 60, seg % 60)
