# -*- coding: utf-8 -*-
"""Exportación a Markdown para pegar en una IA correctora."""
from datetime import datetime
from . import banco, historial
from .analisis import fmt

PROMPT = ("Eres un examinador de Linguaskill Speaking de Cambridge. Te paso la transcripción literal de mis respuestas a un test completo de práctica, con métricas de fluidez. Mi nivel actual es B1 y necesito B2 (160 en la escala Cambridge); la nota global del examen es la media de los cuatro módulos y no hay mínimo por destreza, así que dime con realismo dónde estoy. Evalúa cada parte por separado con los criterios oficiales: cumplimiento de la tarea (puntos cubiertos, conclusión si la hay), fluidez (pausas, muletillas, uso del tiempo), gramática (variedad y errores, especialmente los típicos de una hispanohablante: tercera persona sin s, people is, I am agree, tiempos mezclados, omisión del sujeto), vocabulario y conectores. Para cada parte: nota estimada en la escala Cambridge (140-159 B1, 160-179 B2, 180-199 C1) con justificación breve, los tres errores más importantes con mi frase original y la versión corregida, y una frase modelo que podría haber usado con mi plantilla. Al final: nota global estimada del módulo, qué parte me baja más la media, y las tres cosas concretas a practicar antes del próximo test. Sé directa y específica; no me des consejos genéricos de mejorar el speaking, solo lo que afecta a estos ejercicios.")

PROMPT_GLOBAL = ("A continuación tienes varios tests completos de práctica, cada uno con el prompt de corrección que uso. "
                 "Primero corrige cada test como indica su prompt (de forma resumida) y después, lo más importante: "
                 "haz un análisis de ERRORES RECURRENTES entre todos los tests (gramática, conectores, estructura, fluidez), "
                 "ordenados por frecuencia, con ejemplos literales míos de varios tests y un plan de práctica concreto. "
                 "Indica también si mi progreso entre tests es real (tendencia de notas, palabras por minuto y pausas).")


def enunciado(parte, ej):
    if parte == "p1":
        return ej["tema"] + "\nYou should say:\n" + "\n".join("- " + p for p in ej["puntos"])
    if parte == "p2_1":
        return (ej["intro"] + " Then summarise the four main points.\n"
                "Puntos clave (lo que había que cubrir):\n" + "\n".join("- " + p for p in ej.get("puntos_clave", [])) +
                "\n\nTexto del audio (lo que escuché):\n" + ej["texto_audio"])
    if parte == "p2_2":
        return (ej["tema"] + "\nTemas: " + ", ".join(ej["puntos"]) + "\nPreguntas (escuchadas por audio):\n" +
                "\n".join("%d. %s" % (i, q) for i, q in enumerate(ej["preguntas"], 1)))
    if parte == "p3":
        return ("Mensaje del amigo/compañero:\n\"" + ej["mensaje"] + "\"\n\nInformación visual (" + ej["titulo_tarjeta"] + "):\n" + ej["tarjeta"])
    if parte == "p4":
        t = ej["enunciado"]
        if ej.get("postura_a"):
            t += "\nPostura A: " + ej["postura_a"] + "\nPostura B: " + ej["postura_b"]
        return t
    return ""


def _bloque_parte(parte, d, notas=True):
    ej = d["ejercicio"]
    L = ["### %s\n" % banco.NOMBRES[parte], "**Enunciado:**\n```\n" + enunciado(parte, ej) + "\n```\n"]
    for i, r in enumerate(d["respuestas"], 1):
        a = r.get("analisis")
        etiqueta = "" if len(d["respuestas"]) == 1 else "**Respuesta %d** — «%s»\n\n" % (i, r.get("pregunta", ""))
        L.append(etiqueta)
        if not a:
            L.append("_(sin análisis disponible)_\n"); continue
        pausas = ", ".join("%s s (en %s s)" % (fmt(p["duracion"]), fmt(p["inicio"])) for p in a["pausas"]) or "ninguna"
        mu = ", ".join("%s ×%d" % kv for kv in a["muletillas"].items()) or "ninguna"
        L.append("- Tiempo disponible: %d s · Tiempo realmente hablado: %s s (%s%%) · Grabado: %s s" %
                 (a["tiempo_disponible"], fmt(a["duracion_hablada"]), a["uso_tiempo_pct"], fmt(a["duracion_grabada"])))
        L.append("- Palabras: %d · Palabras por minuto (hablando): %d" % (a["palabras"], a["wpm"]))
        if a.get("tardo_en_empezar") is not None:
            L.append("- Tardé en empezar a hablar: %s s" % fmt(a["tardo_en_empezar"]))
        L.append("- Pausas largas (>1,5 s): %d — %s" % (a["n_pausas"], pausas))
        L.append("- Muletillas detectadas: %s" % mu)
        L.append("\n**Transcripción literal con marcas de pausa:**\n```\n" + (a["transcripcion"] or "(vacía: no se detectó voz)") + "\n```\n")
    if notas and d.get("notas"):
        L.append("_Mis notas durante la preparación:_ " + d["notas"].replace("\n", " / ") + "\n")
    return "\n".join(L)


def test_a_md(resultado, con_prompt=True, titulo_nivel="#"):
    L = []
    if con_prompt:
        L += [PROMPT, "", "---", ""]
    f = datetime.fromisoformat(resultado["fecha"]).strftime("%d/%m/%Y %H:%M")
    L.append("%s Linguaskill Speaking — Test %s (%s)\n" % (titulo_nivel, resultado["test"], f))
    for parte in banco.PARTES:
        if parte in resultado["partes"]:
            L.append(_bloque_parte(parte, resultado["partes"][parte]))
    return "\n".join(L)


def todos_a_md():
    h = [e for e in historial.cargar() if e["tipo"] == "test" and historial.area_de(e) == "speaking"]
    if not h:
        return None
    L = [PROMPT_GLOBAL, "", "## Prompt de corrección de cada test", "", PROMPT, "", "---", ""]
    for e in sorted(h, key=lambda e: e["fecha"]):
        r = historial.cargar_resultado(e)
        if r:
            nota = ("  — nota que me dio la IA: %s" % e["nota_ia"]) if e.get("nota_ia") else ""
            L.append("## Test %d%s\n" % (e["test"], nota))
            L.append(test_a_md(r, con_prompt=False, titulo_nivel="###"))
            L.append("\n---\n")
    return "\n".join(L)
