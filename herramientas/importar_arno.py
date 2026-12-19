# -*- coding: utf-8 -*-
"""Descarga las 5 páginas públicas de Arno y las convierte a datos/ejercicios.json.

Uso:  python herramientas/importar_arno.py
- Escribe SOLO en datos/local/ejercicios.json (ignorado por git); no toca el banco propio datos/ejercicios.json.
  El programa usa datos/local/ si existe; para volver al banco propio borra esa carpeta.
- Los 15 ejercicios de Arno ocupan los tests 1-15; los tests 16+ siguen siendo del banco propio.
- Si una página no se puede descargar o no da 15 ejercicios, esa parte conserva el banco propio
  y queda anotado en "origen_partes".
Solo usa la biblioteca estándar. El contenido descargado es para práctica personal: no lo subas a ningún repositorio.
"""
import json, re, sys, urllib.request, html as H
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROPIO = RAIZ / "datos" / "ejercicios.json"
DEST = RAIZ / "datos" / "local" / "ejercicios.json"
BASE = "https://goarno.io/blog/speaking-part-%s-practice-questions-with-answers-linguaskill-general"
URLS = {
    "p1": BASE % "1-presentation", "p2_1": BASE % "2-1-summary", "p2_2": BASE % "2-2-discussion",
    "p3": BASE % "3-recommendation", "p4": BASE % "4-argument-evaluation",
}

def bajar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", errors="replace")

def limpia(s):
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return H.unescape(s).replace("\xa0", " ").strip()

def parrafos(bloque):
    return [limpia(p) for p in re.findall(r"<p>(.*?)</p>", bloque, flags=re.S) if limpia(p)]

def bloques(h):
    """Devuelve lista de HTML por 'Practice Question N'."""
    partes = re.split(r'<h2 id="question-\d+">Practice Question \d+</h2>', h)[1:]
    return [re.split(r"<!--kg-card-end", p)[0] for p in partes]

def modelos(b):
    return [limpia(m) for m in re.findall(r"<h3>Sample Response</h3>\s*<p><em>(.*?)</em></p>", b, flags=re.S)]

def puntos(texto):
    return [l.lstrip("- ").strip() for l in texto.split("\n") if l.strip().startswith("-")]

def p1(h):
    out = []
    for i, b in enumerate(bloques(h), 1):
        ps = parrafos(b.split("<h3>")[0])
        tema = ps[0]
        pts = puntos(next((p for p in ps if p.startswith("You should say")), ""))
        out.append({"id": i, "tema": tema, "puntos": pts, "modelo": " ".join(modelos(b))})
    return out

def p2_1(h):
    out = []
    for i, b in enumerate(bloques(h), 1):
        cab = b.split("<audio")[0]
        ps = parrafos(cab)
        det = re.search(r"<details>.*?</details>", b, flags=re.S)
        texto = " ".join(parrafos(det.group(0))) if det else ""
        out.append({"id": i, "intro": ps[0] if ps else "", "texto_audio": texto,
                    "puntos_clave": [], "modelo": " ".join(modelos(b))})
    return out

def p2_2(h):
    out = []
    for i, b in enumerate(bloques(h), 1):
        ps = parrafos(b.split("<audio")[0])
        intro = ps[0] if ps else ""
        pts = puntos(next((p for p in ps if "questions are about" in p), ""))
        qs = [" ".join(parrafos(d)) for d in re.findall(r"<details>.*?</details>", b, flags=re.S)]
        out.append({"id": i, "tema": intro, "puntos": pts, "preguntas": qs, "modelos": modelos(b)})
    return out

def p3(h):
    out = []
    for i, b in enumerate(bloques(h), 1):
        alt = re.search(r'alt="(.*?)"', b, flags=re.S)
        alt = H.unescape(alt.group(1)) if alt else ""
        ps = parrafos(re.sub(r"<figure.*?</figure>", "", b.split("<h3>")[0], flags=re.S))
        msg = next((p for p in ps if p.startswith('"') or p.startswith("\u201c")), ps[1] if len(ps) > 1 else "")
        out.append({"id": i, "mensaje": msg.strip('"\u201c\u201d'), "titulo_tarjeta": "Information",
                    "tarjeta": alt, "alt": alt, "modelo": " ".join(modelos(b))})
    return out

def p4(h):
    out = []
    for i, b in enumerate(bloques(h), 1):
        ps = parrafos(b.split("<h3>")[0])
        out.append({"id": i, "enunciado": "\n".join(ps), "postura_a": "", "postura_b": "",
                    "modelo": "\n".join(modelos(b))})
    return out

PARSERS = {"p1": p1, "p2_1": p2_1, "p2_2": p2_2, "p3": p3, "p4": p4}

def main():
    if not PROPIO.exists():
        sys.exit("Falta datos/ejercicios.json (ejecuta primero generar_banco_propio.py)")
    datos = json.loads(PROPIO.read_text(encoding="utf-8"))
    propio = json.loads(PROPIO.read_text(encoding="utf-8"))["partes"]
    origen = datos.setdefault("origen_partes", {})
    for k, url in URLS.items():
        try:
            lista = PARSERS[k](bajar(url))
            if len(lista) != 15 or any(not e.get("modelo") and not e.get("modelos") for e in lista):
                raise ValueError("la página no dio 15 ejercicios completos (%d)" % len(lista))
            datos["partes"][k] = lista + [dict(e, id=len(lista) + j) for j, e in enumerate(propio[k][len(lista):], 1)]
            origen[k] = "arno"
            print("OK   ", k, "- 15 ejercicios importados")
        except Exception as e:
            origen.setdefault(k, "propio")
            print("FALLO", k, "-", e, "-> se mantiene el banco existente")
    datos["fuente"] = "mixto: ver origen_partes"
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Guardado", DEST)

if __name__ == "__main__":
    main()
