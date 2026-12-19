# -*- coding: utf-8 -*-
"""Recordatorio de plantillas (solo modo práctica). Editable en datos/plantillas.json."""
import json
from .config import DATOS

DEFECTO = {
 "p1": {"apertura": "I'd like to talk about… / I'm going to talk about… There are three things I'd like to mention.",
        "conectores": "First of all… / Another thing is… / Finally… / For example… / This is because…",
        "cierre": "So, to sum up, … / That's why I think …",
        "ojo": "Cubre los 3 puntos y desarrolla uno con una razón o ejemplo. Sujeto siempre: 'She works', 'People are'."},
 "p2_1": {"apertura": "The speaker said that… / The talk was about… There were four main points.",
          "conectores": "Firstly… / She also mentioned… / Another point was… / Finally…",
          "cierre": "So, those were the four main points.",
          "ojo": "Pasado/estilo indirecto: 'said that', 'told us that'. No des tu opinión: resume los 4 puntos."},
 "p2_2": {"apertura": "Well, I think… / In my case… / Personally, I…",
          "conectores": "because… / for example… / so… / although…",
          "cierre": "That's why… / So, in general…",
          "ojo": "20 segundos: opinión + razón + ejemplo. Sin silencios: empieza ya con 'Well,'."},
 "p3": {"apertura": "Hi [name]. Thanks for your message. I think you should… / I'd recommend…",
        "conectores": "The reason is that… / It's cheaper/quicker/better because… / On the other hand… / Unlike…",
        "cierre": "So, I'd choose… because… Let me know what you decide!",
        "ojo": "Recomienda UNA opción, razona con datos de la tarjeta y descarta las otras dos."},
 "p4": {"apertura": "Some people think that… while others believe that…",
        "conectores": "On the one hand… / On the other hand… / However… / In my opinion…",
        "cierre": "In conclusion, I think… because… / Overall, I agree more with…",
        "ojo": "Presenta las dos posturas, da tu opinión y CIERRA con conclusión."},
 "email": {"apertura": "Dear Mr/Ms … , (formal)  ·  Hi Sam, (informal)\nI'm writing to … / Thanks for your email about …",
           "conectores": "First of all… / Also… / As for … / Regarding … / Unfortunately… / Could you possibly…?",
           "cierre": "I look forward to hearing from you. / Let me know what you think.\nYours sincerely, / Best wishes, + nombre",
           "ojo": "Cubre TODOS los puntos del enunciado, uno por frase o párrafo corto. Registro constante (sin I'm gonna en formal). Mínimo 50 palabras; apunta a 70-90."},
 "essay": {"apertura": "Nowadays, … is a controversial issue. Some people argue that … , while others claim that … In my opinion, …",
           "conectores": "Firstly… / In addition… / For instance… / However… / Admittedly… / Nevertheless… / As a result…",
           "cierre": "To sum up, … / All things considered, I firmly believe that … (sin ideas nuevas)",
           "ojo": "4-5 párrafos: introducción con postura → desarrollo 1 (argumento + explicación + ejemplo) → desarrollo 2 (o contraargumento rebatido) → conclusión. Mínimo 250 palabras; apunta a 280-330. Parafrasea el enunciado, no lo copies."},
}

def cargar():
    """Plantillas por defecto, con las tuyas de datos/plantillas.json por encima (si existe)."""
    d = {k: dict(v) for k, v in DEFECTO.items()}
    f = DATOS / "plantillas.json"
    if f.exists():
        try:
            for k, v in json.loads(f.read_text(encoding="utf-8")).items():
                d.setdefault(k, {}).update(v)
        except Exception:
            pass
    return d
