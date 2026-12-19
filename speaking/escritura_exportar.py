# -*- coding: utf-8 -*-
"""Exportación a Markdown (prompt de corrección + enunciado + texto + datos medidos) para pegar en una IA."""
from datetime import datetime
from . import banco, historial
from .escritura_analisis import fmt_tiempo

_REGLAS = """
Reglas adicionales para tu respuesta:
- Usa EXACTAMENTE las cifras del bloque «Datos medidos por la app» (palabras, párrafos, tiempo): no recuentes tú, porque las IAs cuentan mal.
- Da una nota en la escala Cambridge (140–159 B1, 160–179 B2, 180–199 C1) para cada criterio y una nota global, con una frase de justificación.
- Cita siempre mi frase literal antes de corregirla o comentarla.
- No reescribas mi texto entero: corrige y mejora solo fragmentos.
- Si no estás seguro de un descriptor o de una nota, dilo en lugar de inventarlo.
"""

PRACTICAR = """7. **Tres cosas concretas a practicar:** las tres acciones más rentables para subir de nivel en mi próximo intento, específicas para este texto (no consejos genéricos), cada una con un mini-ejercicio."""

PROMPT_ESSAY = """Actúa como un examinador oficial de Cambridge experto en el examen Linguaskill General (Writing, Parte 2 – Essay de opinión, versión actual).

Voy a pegarte a continuación el enunciado y mi redacción. Evalúala siguiendo estrictamente los 3 criterios oficiales de la rúbrica de Cambridge Linguaskill Writing Assessment Criteria (March 2024):
1. **Communicative Achievement** (convenciones del género ensayo, cumplimiento de la tarea, postura clara, registro formal/académico, atención del lector e ideas complejas vs. simples).
2. **Organisation** (texto bien organizado y coherente, estructura en **4-5 párrafos** claros, uso natural y variado de conectores y patrones organizativos sin abusar de plantillas memorizadas).
3. **Language** (rango de vocabulario incluyendo léxico menos común de forma precisa, variedad y control de estructuras gramaticales simples y complejas, y frecuencia/gravedad de los errores).

Ten en cuenta también estos parámetros específicos de mi objetivo:
- **Extensión:** Mínimo 250 palabras (ideal 280–330 palabras).
- **Estructura esperada:** 4–5 párrafos bien diferenciados (Introducción que reformula y da postura → Desarrollo 1 con argumento + explicación + ejemplo → Desarrollo 2 con segundo argumento o contraargumento rebatido → [Opcional Desarrollo 3] → Conclusión sin ideas nuevas que reafirma la postura).
- **Uso del enunciado:** Valorar que integre/considere las opiniones del enunciado *pero usando mis propias palabras* y añadiendo ideas propias.

Quiero que tu respuesta incluya exactamente las siguientes secciones:

1. **Nivel estimado (MCER):** Dime qué nivel exacto obtendría mi texto según los descriptores de Cambridge (B1, B2, C1 o C2), indicando si estoy en el borde de un nivel (ej. B2+, C1 sólido) y justificando brevemente por qué.
2. **Recuento, estructura y cumplimiento de la tarea:**
   - Número exacto de palabras (y si cumple el mínimo de 250).
   - Evaluación de la división en 4-5 párrafos (equilibrio entre introducción, cuerpo y conclusión).
   - Comprobación de si hay una postura clara de principio a fin, si se rebate un contraargumento (clave para C1) y si se han parafraseado las ideas del enunciado.
3. **Evaluación según la rúbrica oficial (Marzo 2024):** Evalúa cada uno de los 3 criterios oficiales (*Communicative Achievement*, *Organisation*, *Language*), asignándoles un nivel individual (B1/B2/C1/C2) y citando qué descriptor concreto cumplo y qué me falta para subir al siguiente nivel.
4. **Corrección detallada de errores:** Lista completa de todos los errores gramaticales, de vocabulario, ortografía, puntuación, mayúsculas/espacios o registro. Usa el formato: *Texto original* → *Corrección* → *Breve explicación*.
5. **Auditoría de conectores y vocabulario:** Señala si he repetido demasiado alguna palabra o conector (como *also*, *good/bad/important*, *people*, etc.) o si he usado conectores de forma poco natural. Propón alternativas precisas y variadas según función (añadir, contrastar, causa/efecto, matizar).
6. **Mejoras de nivel (Upgrade a C1):** Elige de 3 a 5 frases correctas pero básicas de mi texto y reescríbelas usando estructuras complejas propias de C1/C2 (condicionales tipo 2/3 o *unless*, pasiva impersonal, oraciones de relativo, inversión suave con *Not only... but also* / *Rarely*, cláusulas de participio o modales de matiz).
""" + PRACTICAR + "\n" + _REGLAS

PROMPT_EMAIL = """Actúa como un examinador oficial de Cambridge experto en el examen Linguaskill General (Writing, Parte 1 – Email, versión actual: mínimo 50 palabras, 25 % de la nota de Writing).

Voy a pegarte a continuación el enunciado y mi email. Evalúalo con los 3 criterios de la rúbrica de Cambridge Linguaskill Writing Assessment Criteria (March 2024), adaptados a un email:
1. **Communicative Achievement** (cubre TODOS los puntos del enunciado, registro adecuado —formal / semi-formal / informal— y constante de principio a fin, fórmulas de saludo y despedida, tono apropiado para el destinatario, propósito claro).
2. **Organisation** (orden lógico, párrafos cortos y claros, conectores sencillos pero naturales, saludo → cuerpo → cierre).
3. **Language** (rango y precisión de vocabulario, variedad y control de la gramática, frecuencia y gravedad de los errores).

Parámetros de mi objetivo:
- **Extensión:** mínimo 50 palabras (ideal 70–100); no hace falta más, pero cada punto del enunciado debe quedar desarrollado con al menos una frase completa.
- **Uso del enunciado:** responder a lo que se pide con mis propias palabras, sin copiar frases del enunciado.

Quiero que tu respuesta incluya exactamente las siguientes secciones:

1. **Nivel estimado (MCER):** nivel (B1, B2, C1 o C2) que obtendría este email, indicando si estoy en el borde de un nivel y por qué.
2. **Cumplimiento de la tarea:** palabras (y si llego a 50), lista punto por punto del enunciado indicando si está cubierto, insuficiente o ausente, y valoración del registro (¿se mantiene? ¿hay fórmulas demasiado formales o informales?).
3. **Evaluación según la rúbrica:** nivel individual (B1/B2/C1/C2) de cada uno de los 3 criterios, con el descriptor que cumplo y lo que me falta para subir.
4. **Corrección detallada de errores:** todos los errores gramaticales, de vocabulario, ortografía, puntuación, mayúsculas o registro. Formato: *Texto original* → *Corrección* → *Breve explicación*.
5. **Fórmulas y vocabulario:** saludo, apertura, petición, disculpa y cierre: ¿son naturales para ese registro? Propón alternativas más precisas y variadas.
6. **Mejoras de nivel (Upgrade a C1):** de 3 a 5 frases correctas pero básicas de mi email reescritas con estructuras más ricas, manteniendo el registro.
""" + PRACTICAR + "\n" + _REGLAS

PROMPT_TEST = """Actúa como un examinador oficial de Cambridge experto en Linguaskill General Writing (formato actual: Tarea 1 Email ≥50 palabras = 25 % de la nota; Tarea 2 Essay de opinión ≥250 palabras = 75 % de la nota; 55 minutos en total).

Te paso el enunciado y mi texto de cada tarea, hechos en condiciones de examen. Evalúa cada tarea con los 3 criterios oficiales de la rúbrica de Cambridge Linguaskill Writing Assessment Criteria (March 2024): **Communicative Achievement**, **Organisation** y **Language**.

Para el EMAIL: cumplimiento de todos los puntos, registro adecuado y constante, saludo/cierre, ≥50 palabras.
Para el ESSAY: 4-5 párrafos (introducción con postura → 2 desarrollos con argumento + explicación + ejemplo, uno de ellos con contraargumento rebatido → conclusión sin ideas nuevas), ≥250 palabras (ideal 280–330), ideas del enunciado parafraseadas con mis palabras y propias.

Quiero que tu respuesta incluya exactamente estas secciones:

1. **Email:** nivel MCER y nota Cambridge por criterio y global; cumplimiento punto por punto; errores en formato *Texto original* → *Corrección* → *Breve explicación*; 2-3 frases mejoradas a C1.
2. **Essay:** nivel MCER y nota por criterio y global; estructura y postura; errores en el mismo formato; auditoría de conectores y vocabulario repetido (*also*, *good/bad/important*, *people*…) con alternativas; 3-5 frases básicas reescritas a C1/C2.
3. **Nota global de Writing:** combina las dos tareas con su ponderación (25 % email, 75 % essay) y dame la nota global en escala Cambridge, indicando qué tarea me baja más la media.
""" + PRACTICAR.replace("7.", "4.") + "\n" + _REGLAS

PROMPT_GLOBAL = """A continuación tienes varios textos míos de Writing de Linguaskill (emails y essays), cada uno con su enunciado y los datos medidos por la app. Primero valora cada uno de forma resumida (nivel MCER y nota Cambridge 140–199, usando mis cifras y no recontando) y después, lo más importante: haz un análisis de ERRORES RECURRENTES entre todos los textos (gramática, vocabulario, conectores, estructura de párrafos, registro), ordenados por frecuencia, con ejemplos literales míos de varios textos, y un plan de práctica concreto de 2 semanas. Indica también si mi progreso es real (tendencia de notas, palabras, párrafos y tiempo). No reescribas mis textos enteros; si no estás segura de algo, dilo."""


# ------------------------------------------------------------------ enunciados
def enunciado(tipo, ej):
    if tipo == "email":
        t = ej["situacion"].strip()
        if ej.get("registro"): t += "\n(Registro: %s)" % ej["registro"]
        if ej.get("puntos"): t += "\nIn your email you should:\n" + "\n".join("- " + p for p in ej["puntos"])
        return t
    return ej["enunciado"].strip()          # las opiniones ya van dentro del enunciado


def _prompt_de(tipo):
    return PROMPT_EMAIL if tipo == "email" else PROMPT_ESSAY


def _datos(tipo, t):
    a = t["analisis"]
    L = ["- Palabras: **%d**%s" % (a["palabras"], (" (mínimo %d: %s)" % (a["minimo"], "SÍ lo cumple" if a["cumple_minimo"] else "NO lo cumple")) if a.get("minimo") else ""),
         "- Párrafos: **%d**%s" % (a["parrafos"], " (objetivo 4–5)" if tipo == "essay" else ""),
         "- Frases: %d · longitud media: %s palabras/frase" % (a["frases"], a["palabras_por_frase"]),
         "- Tiempo usado en esta tarea: %s%s" % (fmt_tiempo(a["segundos"]), (" de %s" % fmt_tiempo(t["limite"])) if t.get("limite") else "")]
    con = "; ".join("%s: %s" % (cat, ", ".join("%s ×%d" % kv for kv in d.items())) for cat, d in a["conectores"].items())
    L.append("- Conectores detectados (%d): %s" % (a["n_conectores"], con or "ninguno"))
    if a["conectores_repetidos"]:
        L.append("- Conectores repetidos (≥3): " + ", ".join("%s ×%d" % kv for kv in a["conectores_repetidos"].items()))
    if a["palabras_vigiladas"]:
        L.append("- Palabras comodín muy usadas: " + ", ".join("%s ×%d" % kv for kv in a["palabras_vigiladas"].items()))
    if a["palabras_repetidas"]:
        L.append("- Otras palabras repetidas (≥4): " + ", ".join("%s ×%d" % kv for kv in a["palabras_repetidas"].items()))
    return "\n".join(L)


def _bloque(tipo, t, titulo_nivel="###"):
    return "\n".join([
        "%s %s\n" % (titulo_nivel, banco.NOMBRES_W[tipo] if t.get("modo_tarea") != "libre" else "Tarea libre (%s)" % tipo),
        "**Enunciado:**\n```\n" + t["enunciado"] + "\n```\n",
        "**Datos medidos por la app (úsalos, no recuentes):**\n" + _datos(tipo, t) + "\n",
        "**Mi texto:**\n```\n" + (t["texto"].strip() or "(vacío)") + "\n```\n"])


def a_md(res, con_prompt=True):
    """Markdown de un resultado de Writing (examen, práctica o libre)."""
    f = datetime.fromisoformat(res["fecha"]).strftime("%d/%m/%Y %H:%M")
    tareas = res["tareas"]
    if res["modo"] == "libre":
        tipo = next(iter(tareas)); prompt = _prompt_de(tareas[tipo].get("tipo", tipo))
        titulo = "Linguaskill Writing — tarea libre (%s) (%s)" % (tareas[tipo].get("tipo", tipo), f)
    elif len(tareas) == 2:
        prompt = PROMPT_TEST; titulo = "Linguaskill Writing — Test %s completo (%s)" % (res["test"], f)
    else:
        tipo = next(iter(tareas)); prompt = _prompt_de(tipo)
        titulo = "Linguaskill Writing — Test %s, %s (%s)" % (res["test"], banco.NOMBRES_W[tipo], f)
    L = []
    if con_prompt: L += [prompt, "", "---", ""]
    L.append("# " + titulo + "\n")
    if len(tareas) == 2:
        L.append("Tiempo total usado: %s de %d min.\n" % (fmt_tiempo(res.get("total_segundos")), banco.MINUTOS_TOTAL))
    for tipo, t in tareas.items():
        L.append(_bloque(t.get("tipo", tipo) if res["modo"] == "libre" else tipo, t))
    return "\n".join(L)


def todos_a_md():
    h = [e for e in historial.cargar() if historial.area_de(e) == "writing"]
    if not h: return None
    L = [PROMPT_GLOBAL, "", "---", ""]
    for e in sorted(h, key=lambda e: e["fecha"]):
        r = historial.cargar_resultado(e)
        if not r: continue
        nota = ("  — nota que me dio la IA: %s" % e["nota_ia"]) if e.get("nota_ia") else ""
        L.append("## %s%s\n" % ("Libre" if r["modo"] == "libre" else "Test %s" % r["test"], nota))
        for tipo, t in r["tareas"].items():
            L.append(_bloque(t.get("tipo", tipo) if r["modo"] == "libre" else tipo, t, "###"))
        L.append("\n---\n")
    return "\n".join(L)
