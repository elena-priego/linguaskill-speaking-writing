# -*- coding: utf-8 -*-
"""Descarga las 2 páginas públicas de Writing de Arno y las guarda en datos/local/escritura.json.

Uso:  python herramientas/importar_arno_escritura.py
- Escribe SOLO en datos/local/ (ignorado por git); no toca el banco propio datos/escritura.json.
- Si una página falla o no da ejercicios completos, esa tarea se queda con el banco propio.
- El contenido descargado es solo para práctica personal: no lo subas a ningún repositorio.
Solo usa la biblioteca estándar."""
import json, re, sys, urllib.request, html as H
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROPIO = RAIZ / "datos" / "escritura.json"
DEST = RAIZ / "datos" / "local" / "escritura.json"
BASE = "https://goarno.io/blog/writing-part-%s-practice-questions-with-answers-linguaskill-general/"
URLS = {"email": BASE % "1-email", "essay": BASE % "2-opinion-essay"}


def bajar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", errors="replace")


def limpia(s):
    s = re.sub(r"<br\s*/?>", "\n", s)
    return H.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").strip()


def bloques(h):
    partes = re.split(r'<h2 id="question-\d+">Practice Question \d+</h2>', h)[1:]
    return [re.split(r"<!--kg-card-end", p)[0] for p in partes]


def enun_y_modelo(b):
    cab, _, resto = b.partition("<h3>")
    ps = [limpia(p) for p in re.findall(r"<p>(.*?)</p>", cab, flags=re.S) if limpia(p)]
    mod = [limpia(m) for m in re.findall(r"<p><em>(.*?)</em></p>", resto, flags=re.S)]
    return ps, "\n\n".join(m for m in mod if m)


def email(h):
    out = []
    for i, b in enumerate(bloques(h), 1):
        ps, modelo = enun_y_modelo(b)
        texto = "\n".join(ps)
        sit, _, resto = texto.partition("Write an email.")
        pts = [l.lstrip("- ").strip() for l in resto.split("\n") if l.strip().startswith("-")]
        out.append({"id": i, "situacion": sit.strip(), "registro": "", "puntos": pts, "modelo": modelo})
    return out


def essay(h):
    out = []
    for i, b in enumerate(bloques(h), 1):
        ps, modelo = enun_y_modelo(b)
        out.append({"id": i, "enunciado": "\n\n".join(ps), "puntos": [], "modelo": modelo})
    return out


def main():
    if not PROPIO.exists(): sys.exit("Falta datos/escritura.json (ejecuta primero generar_banco_escritura.py)")
    datos = json.loads(PROPIO.read_text(encoding="utf-8"))
    origen = {}
    for k, fn in (("email", email), ("essay", essay)):
        try:
            lista = fn(bajar(URLS[k]))
            if len(lista) < 5 or any(not e["modelo"] or len(e.get("situacion", e.get("enunciado", ""))) < 40 for e in lista):
                raise ValueError("la página no dio ejercicios completos (%d)" % len(lista))
            if k == "email" and any(not e["puntos"] for e in lista): raise ValueError("faltan puntos en algún email")
            datos[k] = lista; origen[k] = "arno"; print("OK   ", k, "-", len(lista), "ejercicios importados")
        except Exception as e:
            origen[k] = "propio"; print("FALLO", k, "-", e, "-> se mantiene el banco propio")
    n = min(len(datos["email"]), len(datos["essay"]))
    datos["fuente"] = "mixto (uso personal): %s" % origen; datos["origen"] = origen
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Guardado", DEST, "·", n, "tests")


if __name__ == "__main__":
    main()
